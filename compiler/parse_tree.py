"""Phase 2 & 3 Shared Data Structure: Parse Tree Node and Tree Printer.

Input:  Grammar rule names (non-terminals), Tokens (terminals), and children.
Processing: Stores the derivation hierarchy produced by Phase 2, and holds
            optional semantic annotations (data_type, symbol) added by Phase 3.
Output: Indented text representation of the Parse Tree (plain or annotated).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from compiler.lexer import Token


@dataclass
class ParseNode:
    """Single node in the Parse Tree (either a grammar rule or a token leaf)."""

    label: str
    token: Token | None = None
    children: list[ParseNode] = field(default_factory=list)
    # Semantic annotations populated during Phase 3
    data_type: str | None = None
    symbol: Any = None

    def add(self, child: ParseNode | None) -> ParseNode | None:
        if child is not None:
            self.children.append(child)
        return child

    def add_token(self, token: Token) -> ParseNode:
        leaf = ParseNode(label=token.type.value, token=token)
        self.children.append(leaf)
        return leaf

    def is_leaf(self) -> bool:
        return self.token is not None and len(self.children) == 0


def format_tree(node: ParseNode, annotated: bool = False, indent: int = 0) -> str:
    """Return an indented string representation of the Parse Tree.

    When annotated=True (Phase 3), includes inferred data types and symbol links.
    """
    prefix = "  " * indent
    if node.token is not None:
        text = f"{prefix}{node.label}: {node.token.lexeme}"
    else:
        text = f"{prefix}{node.label}"

    if annotated:
        notes: list[str] = []
        if node.data_type is not None:
            notes.append(f"type: {node.data_type}")
        if node.symbol is not None:
            notes.append(
                f"symbol: {node.symbol.name} ({node.symbol.kind}, scope: {node.symbol.scope_name}, line {node.symbol.line})"
            )
        if notes:
            text += "  [" + "; ".join(notes) + "]"

    lines = [text]
    for child in node.children:
        lines.append(format_tree(child, annotated=annotated, indent=indent + 1))
    return "\n".join(lines)
