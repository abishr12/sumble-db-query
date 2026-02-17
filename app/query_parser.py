from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Union

# --- IR node types ---


@dataclass(frozen=True)
class Leaf:
    """A single filter condition: one field name and one value."""

    field: str
    value: str


@dataclass(frozen=True)
class OpAnd:
    """All children must match."""

    children: list[Node] = field(default_factory=list)


@dataclass(frozen=True)
class OpOr:
    """At least one child must match."""

    children: list[Node] = field(default_factory=list)


@dataclass(frozen=True)
class OpNot:
    """Inner node must not match."""

    inner: Node


Node = Union[Leaf, OpAnd, OpOr, OpNot]


def parse(node: dict[str, Any]) -> Node:
    """
    Recursively parse an AST-style dict into a Node tree.
    Raises ValueError for unrecognised structure.
    """
    if not isinstance(node, dict):
        raise ValueError(f"Expected a dict, got {type(node).__name__}")

    keys = set(node.keys())

    structural_keys = keys & {"AND", "OR", "NOT"}
    # Malformed input: More than one op has been used
    if len(structural_keys) > 1:
        raise ValueError(
            f"Node cannot have multiple structural keys: {structural_keys}"
        )

    if "AND" in keys:
        return OpAnd(children=[parse(child) for child in node["AND"]])

    if "OR" in keys:
        return OpOr(children=[parse(child) for child in node["OR"]])

    if "NOT" in keys:
        return OpNot(inner=parse(node["NOT"]))
    
    if len(keys) != 1:
        raise ValueError(f"Leaf node must have exactly one filter key, got: {keys}")

    field_name = next(iter(keys))
    return Leaf(field=field_name, value=str(node[field_name]))
