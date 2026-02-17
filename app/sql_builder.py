from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.query_parser import Leaf, Node, OpAnd, OpNot, OpOr

# --- Field config ---


@dataclass(frozen=True)
class FieldConfig:
    """Defines how to build an ID subquery for one filter field."""

    sql_template: str  # must contain {param} as the placeholder token


# Mapping of allowed field names to their SQL subquery templates.
# To add a new field: add one entry here. No other changes needed.
FIELD_CONFIG: dict[str, FieldConfig] = {
    "organization": FieldConfig(
        sql_template="""
            SELECT jp.id FROM job_posts jp
            JOIN organizations o ON jp.organization_id = o.id
            WHERE LOWER(o.name) = LOWER({param})
        """
    ),
    "tech": FieldConfig(
        sql_template="""
            SELECT jp.id FROM job_posts jp
            JOIN job_posts_tech jpt ON jp.id = jpt.job_post_id
            JOIN tech t ON jpt.tech_id = t.id
            WHERE LOWER(t.slug) = LOWER({param})
        """
    ),
    "job_function": FieldConfig(
        sql_template="""
            SELECT jp.id FROM job_posts jp
            JOIN job_posts_job_functions jpjf ON jp.id = jpjf.job_post_id
            JOIN job_functions jf ON jpjf.job_function_id = jf.id
            WHERE LOWER(jf.slug) = LOWER({param})
        """
    ),
}

# Final SELECT that fetches job details for the filtered IDs
_DETAILS_SQL = """
WITH filtered_ids AS ({ids_sql})
SELECT
    jp.id,
    o.name AS organization,
    COALESCE(
        (SELECT array_agg(t.slug)
         FROM job_posts_tech jpt
         JOIN tech t ON jpt.tech_id = t.id
         WHERE jpt.job_post_id = jp.id),
        ARRAY[]::text[]
    ) AS technologies,
    COALESCE(
        (SELECT array_agg(jf.slug)
         FROM job_posts_job_functions jpjf
         JOIN job_functions jf ON jpjf.job_function_id = jf.id
         WHERE jpjf.job_post_id = jp.id),
        ARRAY[]::text[]
    ) AS job_functions,
    jp.datetime_pulled
FROM job_posts jp
JOIN organizations o ON jp.organization_id = o.id
WHERE jp.id IN (SELECT id FROM filtered_ids)
LIMIT {limit}
"""


def _build_ids_sql(node: Node, params: list[Any], num: int) -> tuple[str, int]:
    """
    Recursively build a SQL fragment returning job_posts.id.
    Appends values to params and uses $num, $num+1, ... as placeholders.
    Returns (sql_fragment, next_num).
    """
    if isinstance(node, Leaf):
        if node.field not in FIELD_CONFIG:
            raise ValueError(f"Unknown filter field: '{node.field}'")
        config = FIELD_CONFIG[node.field]
        params.append(node.value)
        sql = f"({config.sql_template.format(param=f'${num}')})"
        return sql, num + 1

    if isinstance(node, OpAnd):
        if not node.children:
            return "(SELECT id FROM job_posts)", num
        parts, n = [], num
        for child in node.children:
            part, n = _build_ids_sql(child, params, n)
            parts.append(part)
        return " INTERSECT ".join(parts), n

    if isinstance(node, OpOr):
        if not node.children:
            return "(SELECT id FROM job_posts WHERE false)", num
        parts, n = [], num
        for child in node.children:
            part, n = _build_ids_sql(child, params, n)
            parts.append(part)
        return " UNION ".join(parts), n

    if isinstance(node, OpNot):
        inner_sql, n = _build_ids_sql(node.inner, params, num)
        return f"((SELECT id FROM job_posts) EXCEPT {inner_sql})", n

    raise ValueError(f"Unknown node type: {type(node)}")


def build_query(node: Node, limit: int = 10) -> tuple[str, list[Any]]:
    """
    Build the full SQL query and params list for the given IR node.
    Returns (sql, params) ready to pass to fetch_jobs.
    """
    params: list[Any] = []
    ids_sql, _ = _build_ids_sql(node, params, 1)
    sql = _DETAILS_SQL.format(ids_sql=ids_sql, limit=limit)
    return sql.strip(), params
