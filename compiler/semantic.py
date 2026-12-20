"""Semantic Analyzer for Mini Java (Phase 3).

Ownership:
- Pass 1 (class / field / method registration, entry-point check) and
  identifier / scope verification: Member 4 (Yosef)
- Type inference and type-checking rules (the "MEMBER 5 SECTION" hooks at the
  bottom of the class): Member 5 (Youssef)

Input:  ParseNode tree from compiler/parser.py (syntactically valid program)
Processing: Pass 1 registers every class, field and method in the SymbolTable.
            Pass 2 walks every method body, entering/exiting scopes and
            resolving each identifier through SymbolTable.lookup().
Output: (annotated_tree, symtab, errors)
"""
from __future__ import annotations

from compiler.lexer import Token, TokenType
from compiler.parse_tree import ParseNode
from compiler.symbol_table import Scope, SymbolEntry, SymbolTable

ERROR_TYPE = "error"

_PRIMITIVE_NAMES = frozenset({"int", "float", "boolean", "char", "String"})


def _first_token(node: ParseNode) -> Token | None:
    """Leftmost terminal token under a node (used for error positions)."""
    if node.token is not None:
        return node.token
    for child in node.children:
        tok = _first_token(child)
        if tok is not None:
            return tok
    return None


def _children(node: ParseNode, label: str) -> list[ParseNode]:
    return [c for c in node.children if c.label == label]


def _child(node: ParseNode, label: str) -> ParseNode | None:
    for c in node.children:
        if c.label == label:
            return c
    return None


class SemanticAnalyzer:
    """Two-pass semantic analyzer."""

    def __init__(self) -> None:
        self.symtab = SymbolTable()
        self.errors: list[str] = []
        # (ClassDecl node, class Scope) for every successfully registered class
        self._classes: list[tuple[ParseNode, Scope]] = []
        # id(declaration node) -> SymbolEntry created in Pass 1
        self._decl_entries: dict[int, SymbolEntry] = {}
        self.current_class: str | None = None
        self.current_method: SymbolEntry | None = None

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def analyze(self, tree: ParseNode) -> ParseNode:
        self._pass1_register(tree)
        self._pass2_check(tree)
        self.symtab.current_scope = self.symtab.global_scope
        return tree

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _error(self, message: str, tok: Token | None, suffix: str = "") -> None:
        if tok is None:
            self.errors.append(f"Semantic Error: {message}.")
            return
        self.errors.append(
            f"Semantic Error: {message} at line {tok.line}, column {tok.column}{suffix}."
        )

    @staticmethod
    def _type_string(type_node: ParseNode | None) -> str:
        """Type node -> 'int', 'String[]', 'Student', ..."""
        if type_node is None or not type_node.children:
            return ERROR_TYPE
        base = type_node.children[0].token
        text = base.lexeme if base is not None else ERROR_TYPE
        if any(c.label == "LSQU" for c in type_node.children):
            text += "[]"
        return text

    def _check_type_exists(self, type_node: ParseNode | None) -> None:
        """A non-primitive type name must be a declared class."""
        if type_node is None or not type_node.children:
            return
        tok = type_node.children[0].token
        if tok is None or tok.lexeme in _PRIMITIVE_NAMES:
            return
        if tok.lexeme not in self.symtab.class_scopes:
            self._error(f"Unknown type '{tok.lexeme}'", tok)

    def _make_entry(
        self,
        name_tok: Token,
        kind: str,
        data_type: str,
        scope_name: str,
        **extra,
    ) -> SymbolEntry:
        return SymbolEntry(
            name=name_tok.lexeme,
            kind=kind,
            data_type=data_type,
            scope_name=scope_name,
            line=name_tok.line,
            column=name_tok.column,
            **extra,
        )

    # ------------------------------------------------------------------
    # PASS 1 (Member 4): register classes, fields and methods
    # ------------------------------------------------------------------

    def _pass1_register(self, program: ParseNode) -> None:
        for class_node in _children(program, "ClassDecl"):
            name_node = _child(class_node, "IDENTIFIER")
            if name_node is None or name_node.token is None:
                continue
            name_tok = name_node.token

            entry = self._make_entry(name_tok, "class", name_tok.lexeme, "global")
            existing = self.symtab.define(entry)
            if existing is not None:
                self._error(
                    f"Class '{name_tok.lexeme}' is already declared",
                    name_tok,
                    f" (first declared at line {existing.line})",
                )
                continue
            name_node.symbol = entry
            name_node.data_type = entry.data_type

            class_scope = self.symtab.enter_scope(name_tok.lexeme)
            self.symtab.class_scopes[name_tok.lexeme] = class_scope
            self._classes.append((class_node, class_scope))
            self.current_class = name_tok.lexeme

            member_list = _child(class_node, "MemberList")
            if member_list is not None:
                for member in _children(member_list, "Member"):
                    for decl in member.children:
                        if decl.label == "FieldDecl":
                            self._register_field(decl)
                        elif decl.label == "MethodDecl":
                            self._register_method(decl)
            self.symtab.exit_scope()

        self._check_entry_point()

    def _modifier_list(self, decl: ParseNode) -> list[str]:
        mods = _child(decl, "Modifiers")
        if mods is None:
            return []
        return [c.token.lexeme for c in mods.children if c.token is not None]

    def _register_field(self, decl: ParseNode) -> None:
        type_node = _child(decl, "Type")
        name_node = _child(decl, "IDENTIFIER")
        if name_node is None or name_node.token is None:
            return
        tok = name_node.token
        self._check_type_exists(type_node)
        entry = self._make_entry(
            tok, "field", self._type_string(type_node), self.symtab.current_scope.name,
            modifiers=self._modifier_list(decl),
        )
        existing = self.symtab.define(entry)
        if existing is not None:
            self._error(
                f"Field '{tok.lexeme}' is already declared in class "
                f"'{self.current_class}'",
                tok,
                f" (first declared at line {existing.line})",
            )
        name_node.symbol = existing or entry
        name_node.data_type = entry.data_type
        self._decl_entries[id(decl)] = entry

    def _register_method(self, decl: ParseNode) -> None:
        ret_node = _child(decl, "ReturnType")
        name_holder = _child(decl, "MethodName")
        if name_holder is None or not name_holder.children:
            return
        name_node = name_holder.children[0]
        if name_node.token is None:
            return
        tok = name_node.token

        if ret_node is not None and ret_node.children and ret_node.children[0].label == "VOID":
            ret_type = "void"
        else:
            type_node = _child(ret_node, "Type") if ret_node is not None else None
            self._check_type_exists(type_node)
            ret_type = self._type_string(type_node)

        param_types: list[str] = []
        param_list = _child(decl, "ParamList")
        if param_list is not None:
            for param in _children(param_list, "Param"):
                ptype = _child(param, "Type")
                self._check_type_exists(ptype)
                param_types.append(self._type_string(ptype))

        entry = self._make_entry(
            tok, "method", ret_type, self.symtab.current_scope.name,
            param_types=param_types, return_type=ret_type,
            modifiers=self._modifier_list(decl),
        )
        existing = self.symtab.define(entry)
        if existing is not None:
            self._error(
                f"Method '{tok.lexeme}' is already declared in class "
                f"'{self.current_class}'",
                tok,
                f" (first declared at line {existing.line})",
            )
        name_node.symbol = existing or entry
        name_node.data_type = ret_type
        self._decl_entries[id(decl)] = entry

    def _check_entry_point(self) -> None:
        """Program must contain 'public static void main' in at least one class."""
        for _, scope in self._classes:
            entry = scope.lookup_local("main")
            if (
                entry is not None
                and entry.kind == "method"
                and "public" in entry.modifiers
                and "static" in entry.modifiers
                and entry.return_type == "void"
            ):
                return
        self._error("Program has no entry point 'public static void main' in any class", None)

    # ------------------------------------------------------------------
    # PASS 2 (Member 4): identifier / scope verification
    # ------------------------------------------------------------------

    def _pass2_check(self, program: ParseNode) -> None:
        for class_node, class_scope in self._classes:
            name_node = _child(class_node, "IDENTIFIER")
            self.current_class = name_node.token.lexeme if name_node and name_node.token else None
            self.symtab.current_scope = class_scope

            member_list = _child(class_node, "MemberList")
            if member_list is None:
                continue
            for member in _children(member_list, "Member"):
                for decl in member.children:
                    if decl.label == "FieldDecl":
                        self._visit_field(decl)
                    elif decl.label == "MethodDecl":
                        self._visit_method(decl, class_scope)
            self.symtab.current_scope = class_scope
        self.current_class = None

    def _visit_field(self, decl: ParseNode) -> None:
        # Initializer may use other fields / methods of the class.
        for child in decl.children:
            if child.label == "Expression":
                self._resolve_expr(child)

    def _visit_method(self, decl: ParseNode, class_scope: Scope) -> None:
        entry = self._decl_entries.get(id(decl))
        holder = _child(decl, "MethodName")
        if entry is None or holder is None:
            return
        self.current_method = entry
        self.symtab.current_scope = class_scope
        self.symtab.enter_scope(f"{self.current_class}.{entry.name}")

        param_list = _child(decl, "ParamList")
        if param_list is not None:
            for param in _children(param_list, "Param"):
                type_node = _child(param, "Type")
                id_node = _child(param, "IDENTIFIER")
                if id_node is None or id_node.token is None:
                    continue
                self._declare_local(id_node, "parameter", self._type_string(type_node))

        # The method body shares the method scope (params and locals live together
        # so that a local can never redeclare a parameter).
        body = _child(decl, "Block")
        if body is not None:
            self._visit_block_contents(body)

        self.symtab.exit_scope()
        self.current_method = None

    # -- declarations ---------------------------------------------------

    def _enclosing_method_scopes(self):
        """Yield the current scope and its parents up to (not including) the class scope."""
        s: Scope | None = self.symtab.current_scope
        while s is not None and s.parent is not None and s.parent is not self.symtab.global_scope:
            yield s
            s = s.parent

    def _declare_local(self, id_node: ParseNode, kind: str, type_str: str) -> SymbolEntry | None:
        """Declare a parameter / local variable. Rejects duplicates within the method."""
        tok = id_node.token
        assert tok is not None
        label = "Parameter" if kind == "parameter" else "Variable"
        current = self.symtab.current_scope

        for scope in self._enclosing_method_scopes():
            existing = scope.lookup_local(tok.lexeme)
            if existing is not None:
                where = (
                    "in this scope"
                    if scope is current
                    else "in an enclosing scope of this method"
                )
                self._error(
                    f"{label} '{tok.lexeme}' is already declared {where}",
                    tok,
                    f" (first declared at line {existing.line})",
                )
                id_node.symbol = existing
                id_node.data_type = ERROR_TYPE
                return None

        entry = self._make_entry(tok, kind, type_str, current.name)
        self.symtab.define(entry)
        id_node.symbol = entry
        id_node.data_type = type_str
        return entry

    # -- statements -----------------------------------------------------

    def _visit_block_contents(self, block: ParseNode) -> None:
        for child in block.children:
            self._visit(child)

    def _visit(self, node: ParseNode) -> None:
        """Statement-level traversal: handles scopes, declarations and identifiers."""
        if node.token is not None:
            return
        label = node.label

        if label == "Block":
            self.symtab.enter_scope("block")
            self._visit_block_contents(node)
            self.symtab.exit_scope()
        elif label == "ForStmt":
            self._visit_for(node)
        elif label == "VarDecl":
            self._visit_var_decl(node)
        elif label == "AssignStmt":
            self._visit_assign(node)
        elif label in ("IfStmt", "WhileStmt"):
            for child in node.children:
                self._visit(child)
        elif label == "ReturnStmt":
            for child in node.children:
                self._visit(child)
        elif label == "Expression":
            self._resolve_expr(node)
        else:  # Statement, StmtList, ExprStmt, ForInit, ForUpdate, ...
            for child in node.children:
                self._visit(child)

    def _visit_for(self, node: ParseNode) -> None:
        self.symtab.enter_scope("for")
        for child in node.children:
            self._visit(child)
        self.symtab.exit_scope()

    def _visit_var_decl(self, node: ParseNode) -> None:
        type_node = _child(node, "Type")
        id_node = _child(node, "IDENTIFIER")
        init = _child(node, "Expression")
        self._check_type_exists(type_node)

        # Resolve the initializer first: 'int x = x + 1;' must not see the new x.
        if init is not None:
            self._resolve_expr(init)

        if id_node is None or id_node.token is None:
            return
        type_str = self._type_string(type_node)
        self._declare_local(id_node, "variable", type_str)

    def _visit_assign(self, node: ParseNode) -> None:
        target = _child(node, "IDENTIFIER")
        if target is not None:
            self._resolve_identifier(target)
        exprs = _children(node, "Expression")
        for expr in exprs:
            self._resolve_expr(expr)

    # -- expressions ----------------------------------------------------

    def _resolve_identifier(self, node: ParseNode) -> SymbolEntry | None:
        """Look an identifier leaf up through all enclosing scopes."""
        tok = node.token
        if tok is None:
            return None
        entry = self.symtab.lookup(tok.lexeme)
        if entry is None:
            self._error(f"Undeclared variable '{tok.lexeme}'", tok)
            node.data_type = ERROR_TYPE
            return None
        if entry.kind == "method":
            self._error(f"'{tok.lexeme}' is a method, not a variable", tok)
            node.symbol = entry
            node.data_type = ERROR_TYPE
            return None
        node.symbol = entry
        node.data_type = entry.data_type
        return entry

    def _callee_identifier(self, node: ParseNode) -> ParseNode | None:
        """If node is just a bare identifier (Primary -> IDENTIFIER), return the leaf."""
        if node.token is not None:
            return node if node.label == "IDENTIFIER" else None
        if node.label == "Primary" and len(node.children) == 1:
            return self._callee_identifier(node.children[0])
        return None

    def _resolve_expr(self, node: ParseNode) -> None:
        """Walk an expression subtree and resolve every identifier / method call."""
        if node.token is not None:
            if node.label == "IDENTIFIER":
                self._resolve_identifier(node)
            return

        if node.label == "Postfix":
            self._resolve_postfix(node)
            return

        for child in node.children:
            self._resolve_expr(child)

    def _resolve_postfix(self, node: ParseNode) -> None:
        inner = node.children[0]
        op = node.children[1] if len(node.children) > 1 else None
        op_type = op.token.type if op is not None and op.token is not None else None

        if op_type is TokenType.LPAR:
            callee = self._callee_identifier(inner)
            method_entry: SymbolEntry | None = None
            if callee is not None and callee.token is not None:
                tok = callee.token
                found = self.symtab.lookup(tok.lexeme)
                if found is None:
                    self._error(f"Undeclared method '{tok.lexeme}'", tok)
                    callee.data_type = ERROR_TYPE
                elif found.kind != "method":
                    self._error(f"'{tok.lexeme}' is not a method", tok)
                    callee.symbol = found
                    callee.data_type = ERROR_TYPE
                else:
                    method_entry = found
                    callee.symbol = found
                    callee.data_type = found.return_type
            else:
                # obj.method(...): resolve the object / member access instead
                self._resolve_expr(inner)
                method_entry = getattr(inner, "symbol", None)
                if method_entry is not None and getattr(method_entry, "kind", None) != "method":
                    method_entry = None
            for child in node.children[2:]:
                self._resolve_expr(child)  # ArgList

        elif op_type is TokenType.LSQU:
            self._resolve_expr(inner)
            for child in node.children[2:]:
                self._resolve_expr(child)  # index expression

        elif op_type is TokenType.DOT:
            self._resolve_expr(inner)
            member = node.children[2] if len(node.children) > 2 else None
            self._resolve_member(inner, member, node)

        else:
            for child in node.children:
                self._resolve_expr(child)

    def _resolve_member(self, obj: ParseNode, member: ParseNode | None, node: ParseNode) -> None:
        """obj.member: if obj is a variable of a declared class type, look the member up."""
        if member is None or member.token is None:
            return
        obj_type = getattr(obj, "data_type", None)
        if obj_type is None and obj.children:
            obj_type = obj.children[0].data_type
        if obj_type in self.symtab.class_scopes:
            found = self.symtab.lookup_in_class(obj_type, member.token.lexeme)
            if found is None:
                self._error(
                    f"Class '{obj_type}' has no member '{member.token.lexeme}'", member.token
                )
                member.data_type = ERROR_TYPE
            else:
                member.symbol = found
                member.data_type = found.return_type if found.kind == "method" else found.data_type
                node.symbol = found


def analyze(tree: ParseNode) -> tuple[ParseNode, SymbolTable, list[str]]:
    """Run semantic analysis. Returns (annotated_tree, symbol_table, semantic_errors)."""
    analyzer = SemanticAnalyzer()
    annotated = analyzer.analyze(tree)
    return annotated, analyzer.symtab, analyzer.errors
