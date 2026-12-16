"""Parse Tree representation and formatting for the Mini Java compiler."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from compiler.lexer import Token


@dataclass
class ParseNode:
    """Represents a node (either non-terminal rule or terminal token) in the Parse Tree."""
    label: str
    token: Token | None = None
    children: list[ParseNode] = field(default_factory=list)
    # Semantic annotations populated during Phase 3
    data_type: str | None = None
    symbol: Any = None

    def add_child(self, child: ParseNode | None) -> None:
        """Appends a non-None child node to this node."""
        if child is not None:
            self.children.append(child)

    @property
    def is_terminal(self) -> bool:
        """Returns True if this node wraps a lexical token."""
        return self.token is not None


def format_tree(node: ParseNode, annotated: bool = False, _indent: int = 0) -> str:
    """Formats a ParseNode hierarchy into a readable indented string."""
    prefix = "  " * _indent

    if node.token is not None:
        line_str = (
            f"{prefix}{node.token.type.value}: '{node.token.lexeme}' "
            f"(line {node.token.line}, col {node.token.column})"
        )
    else:
        line_str = f"{prefix}{node.label}"

    if annotated:
        ann_parts: list[str] = []
        if node.data_type is not None:
            ann_parts.append(f"type: {node.data_type}")
        if node.symbol is not None:
            sym_name = getattr(node.symbol, "name", str(node.symbol))
            ann_parts.append(f"symbol: {sym_name}")
        if ann_parts:
            line_str += f" [{'; '.join(ann_parts)}]"

    lines = [line_str]
    for child in node.children:
        lines.append(format_tree(child, annotated=annotated, _indent=_indent + 1))

    return "\n".join(lines)