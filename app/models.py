from __future__ import annotations

from datetime import datetime
from typing import Union

from pydantic import BaseModel, Field, model_validator


# --- Request (AST-style query) ---
class QueryLeaf(BaseModel):
    """Single filter: exactly one of tech, organization, job_function."""

    tech: str | None = None
    organization: str | None = None
    job_function: str | None = None

    # TODO: mod validation to remove this since we want to allow for max extensibility
    @model_validator(mode="after")
    def exactly_one_field(self) -> "QueryLeaf":
        set_count = sum(
            1 for v in (self.tech, self.organization, self.job_function) if v is not None
        )
        if set_count != 1:
            raise ValueError("Exactly one of tech, organization, job_function must be set")
        return self

class AndQuery(BaseModel):
    AND: list["Query"]


class OrQuery(BaseModel):
    OR: list["Query"]


class NotQuery(BaseModel):
    NOT: "Query"


Query = Union[AndQuery, OrQuery, NotQuery, QueryLeaf]


# Resolve forward references for AND/OR/NOT
AndQuery.model_rebuild()
OrQuery.model_rebuild()
NotQuery.model_rebuild()

# --- Response (job result) ---

class JobResult(BaseModel):
    """One job in the query response."""

    id: int
    organization: str
    technologies: list[str] = Field(default_factory=list)
    job_functions: list[str] = Field(default_factory=list)
    datetime_pulled: datetime | None = None