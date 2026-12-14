"""Phase 3: Hierarchical (Scoped) Symbol Table for Mini Java.

Input:  Declarations (classes, fields, methods, parameters, local variables)
        and scope enter/exit calls during Semantic Analysis.
Processing: Maintains a tree of Scope objects (global -> class -> method -> block)
            with parent pointers for nested name lookup and child lists so all
            scopes can be printed in the final Symbol Table dump.
Output: Symbol lookup results and a complete formatted Symbol Table dump.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SymbolEntry:
    """Metadata stored for a declared class, field, method, parameter, or variable."""

    name: str
    kind: str  # "class", "field", "method", "parameter", "variable"
    data_type: str  # "int", "float", "boolean", "char", "String", "void", "int[]", etc.
    scope_name: str
    line: int
    column: int
    param_types: list[str] = field(default_factory=list)
    return_type: str | None = None
    modifiers: list[str] = field(default_factory=list)

    def format(self) -> str:
        base = (
            f"Name: {self.name}, Kind: {self.kind}, Type: {self.data_type}, "
            f"Scope: {self.scope_name}, Line: {self.line}, Column: {self.column}"
        )
        if self.kind == "method":
            params = ", ".join(self.param_types) if self.param_types else "none"
            base += f", Params: ({params}), Return: {self.return_type}"
        return base


class Scope:
    """Single lexical scope holding its own entries and a link to its enclosing scope."""

    def __init__(self, name: str, parent: Scope | None = None) -> None:
        self.name = name
        self.parent = parent
        self.entries: dict[str, SymbolEntry] = {}
        self.children: list[Scope] = []

    def define(self, entry: SymbolEntry) -> SymbolEntry | None:
        """Define an entry in this scope.

        Returns the existing SymbolEntry if the name is already declared in
        this scope; otherwise stores the new entry and returns None.
        """
        if entry.name in self.entries:
            return self.entries[entry.name]
        self.entries[entry.name] = entry
        return None

    def lookup_local(self, name: str) -> SymbolEntry | None:
        return self.entries.get(name)

    def lookup(self, name: str) -> SymbolEntry | None:
        """Search this scope and then walk enclosing parent scopes."""
        current: Scope | None = self
        while current is not None:
            if name in current.entries:
                return current.entries[name]
            current = current.parent
        return None


class SymbolTable:
    """Hierarchical Symbol Table supporting nested scopes and full scope dumping."""

    def __init__(self) -> None:
        self.global_scope = Scope("global", parent=None)
        self.current_scope = self.global_scope
        self.class_scopes: dict[str, Scope] = {}

    def enter_scope(self, name: str) -> Scope:
        """Create a new child scope under the current scope and move into it."""
        child = Scope(name=name, parent=self.current_scope)
        self.current_scope.children.append(child)
        self.current_scope = child
        return child

    def exit_scope(self) -> None:
        """Return to the enclosing parent scope."""
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def define(self, entry: SymbolEntry) -> SymbolEntry | None:
        """Register an entry in the current scope. Returns existing entry on conflict."""
        return self.current_scope.define(entry)

    def lookup(self, name: str) -> SymbolEntry | None:
        """Find an identifier in the current scope or any enclosing scope."""
        return self.current_scope.lookup(name)

    def lookup_current(self, name: str) -> SymbolEntry | None:
        """Find an identifier only in the current scope."""
        return self.current_scope.lookup_local(name)

    def lookup_in_class(self, class_name: str, member_name: str) -> SymbolEntry | None:
        """Find a field or method declared directly inside a given class."""
        scope = self.class_scopes.get(class_name)
        if scope is None:
            return None
        return scope.lookup_local(member_name)

    def format_dump(self) -> str:
        """Format every scope and its entries for the Phase 3 Symbol Table Dump."""
        lines: list[str] = []
        self._dump_scope(self.global_scope, lines, indent=0)
        return "\n".join(lines) if lines else "(empty)"

    def _dump_scope(self, scope: Scope, lines: list[str], indent: int) -> None:
        prefix = "  " * indent
        lines.append(f"{prefix}[Scope: {scope.name}]")
        if not scope.entries:
            lines.append(f"{prefix}  (no entries)")
        else:
            for entry in scope.entries.values():
                lines.append(f"{prefix}  {entry.format()}")
        for child in scope.children:
            self._dump_scope(child, lines, indent + 1)
