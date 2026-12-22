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
_NUMERIC_TYPES = frozenset({"int", "float"})
_BINARY_LABELS = frozenset(
    {"LogicalOr", "LogicalAnd", "Equality", "Relational", "Additive", "Multiplicative"}
)


def is_compatible(target_type: str, value_type: str) -> bool:
    """Return True if value_type can be assigned/passed to target_type.

    Compatible means identical types, or widening int -> float.
    ERROR_TYPE is compatible with everything to prevent cascading errors.
    """
    if target_type == ERROR_TYPE or value_type == ERROR_TYPE:
        return True
    if target_type == value_type:
        return True
    if target_type == "float" and value_type == "int":
        return True
    return False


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
        self._check_types(tree)  # Member 5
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
        entry = self._decl_entries.get(id(decl))
        for child in decl.children:
            if child.label == "Expression":
                expr_type = self._resolve_expr(child)
                if entry is not None and not is_compatible(entry.data_type, expr_type):
                    tok = _first_token(child) or _child(decl, "IDENTIFIER").token
                    self._error(
                        f"Type mismatch. Field '{entry.name}' is declared as {entry.data_type}, "
                        f"but a {expr_type} value was provided",
                        tok,
                    )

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
            if (
                entry.return_type is not None
                and entry.return_type != "void"
                and not self._definitely_returns(body)
            ):
                m_tok = _first_token(holder)
                self._error(
                    f"Non-void method '{entry.name}' (return type {entry.return_type}) "
                    f"must return a value on all paths",
                    m_tok,
                )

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
        elif label == "IfStmt":
            self._visit_condition_stmt(node, "if")
        elif label == "WhileStmt":
            self._visit_condition_stmt(node, "while")
        elif label == "ReturnStmt":
            self._visit_return(node)
        elif label == "Expression":
            self._resolve_expr(node)
        else:  # Statement, StmtList, ExprStmt, ForInit, ForUpdate, ...
            for child in node.children:
                self._visit(child)

    def _visit_condition_stmt(self, node: ParseNode, kind: str) -> None:
        cond = _child(node, "Expression")
        if cond is not None:
            cond_type = self._resolve_expr(cond)
            if cond_type != "boolean" and cond_type != ERROR_TYPE:
                self._error(
                    f"Condition in '{kind}' statement must be of type boolean, but found {cond_type}",
                    _first_token(cond),
                )
        for child in node.children:
            if child is not cond:
                self._visit(child)

    def _visit_return(self, node: ParseNode) -> None:
        expr = _child(node, "Expression")
        ret_tok = _first_token(node)
        if self.current_method is None:
            if expr is not None:
                self._resolve_expr(expr)
            return

        expected = self.current_method.return_type or "void"
        if expected == "void":
            if expr is not None:
                self._resolve_expr(expr)
                self._error(
                    f"Void method '{self.current_method.name}' must not return a value",
                    ret_tok,
                )
            return

        if expr is None:
            self._error(
                f"Method '{self.current_method.name}' must return a value of type {expected}",
                ret_tok,
            )
            return

        actual = self._resolve_expr(expr)
        if not is_compatible(expected, actual):
            self._error(
                f"Return type mismatch. Method '{self.current_method.name}' expects {expected}, "
                f"but found {actual}",
                _first_token(expr) or ret_tok,
            )

    def _visit_for(self, node: ParseNode) -> None:
        self.symtab.enter_scope("for")
        cond = _child(node, "Expression")
        for child in node.children:
            if child is cond:
                cond_type = self._resolve_expr(cond)
                if cond_type != "boolean" and cond_type != ERROR_TYPE:
                    self._error(
                        f"Condition in 'for' statement must be of type boolean, but found {cond_type}",
                        _first_token(cond),
                    )
            else:
                self._visit(child)
        self.symtab.exit_scope()

    def _visit_var_decl(self, node: ParseNode) -> None:
        type_node = _child(node, "Type")
        id_node = _child(node, "IDENTIFIER")
        init = _child(node, "Expression")
        self._check_type_exists(type_node)

        # Resolve the initializer first: 'int x = x + 1;' must not see the new x.
        init_type: str | None = None
        if init is not None:
            init_type = self._resolve_expr(init)

        if id_node is None or id_node.token is None:
            return
        type_str = self._type_string(type_node)
        if init is not None and init_type is not None and not is_compatible(type_str, init_type):
            self._error(
                f"Type mismatch. Variable '{id_node.token.lexeme}' is declared as {type_str}, "
                f"but a {init_type} value was provided",
                _first_token(init) or id_node.token,
            )
        self._declare_local(id_node, "variable", type_str)

    def _visit_assign(self, node: ParseNode) -> None:
        target = _child(node, "IDENTIFIER")
        entry = self._resolve_identifier(target) if target is not None else None
        target_type = target.data_type if target is not None and target.data_type else ERROR_TYPE
        exprs = _children(node, "Expression")
        has_index = _child(node, "LSQU") is not None

        if has_index and len(exprs) >= 2:
            idx_expr, rhs_expr = exprs[0], exprs[1]
            idx_type = self._resolve_expr(idx_expr)
            if idx_type != "int" and idx_type != ERROR_TYPE:
                self._error(
                    f"Array index must be of type int, but found {idx_type}",
                    _first_token(idx_expr),
                )
            if target_type != ERROR_TYPE:
                if not target_type.endswith("[]"):
                    self._error(
                        f"Indexing applied to non-array type {target_type}",
                        target.token if target is not None else None,
                    )
                    target_type = ERROR_TYPE
                else:
                    target_type = target_type[:-2]
            rhs_type = self._resolve_expr(rhs_expr)
        elif exprs:
            rhs_expr = exprs[-1]
            rhs_type = self._resolve_expr(rhs_expr)
        else:
            return

        if entry is not None and not is_compatible(target_type, rhs_type):
            self._error(
                f"Type mismatch. Variable '{entry.name}' is declared as {target_type}, "
                f"but a {rhs_type} value was provided",
                _first_token(rhs_expr) or (target.token if target is not None else None),
            )

    def _definitely_returns(self, node: ParseNode) -> bool:
        """Return True if control flow through node is guaranteed to hit a return."""
        if node.label == "ReturnStmt":
            return True
        if node.label == "Statement":
            return any(self._definitely_returns(c) for c in node.children)
        if node.label == "Block":
            stmt_list = _child(node, "StmtList")
            if stmt_list is None:
                return False
            return any(self._definitely_returns(s) for s in stmt_list.children)
        if node.label == "IfStmt":
            has_else = any(c.label == "ELSE" for c in node.children)
            if not has_else:
                return False
            branches = _children(node, "Statement")
            if len(branches) >= 2:
                return self._definitely_returns(branches[0]) and self._definitely_returns(branches[1])
        return False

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

    # ------------------------------------------------------------------
    # MEMBER 5 SECTION: type inference & type checking
    # ------------------------------------------------------------------

    def _resolve_expr(self, node: ParseNode) -> str:
        """Walk an expression subtree, resolve names, infer types, and annotate nodes."""
        if node.token is not None:
            if node.label == "IDENTIFIER":
                self._resolve_identifier(node)
                return node.data_type or ERROR_TYPE
            if node.label == "NUMBER":
                t = "float" if "." in node.token.lexeme else "int"
                node.data_type = t
                return t
            if node.label == "BOOLEAN":
                node.data_type = "boolean"
                return "boolean"
            if node.label == "STRING":
                lex = node.token.lexeme
                if lex.startswith("'"):
                    inner = lex[1:-1]
                    if len(inner) == 1 or (len(inner) == 2 and inner.startswith("\\")):
                        node.data_type = "char"
                        return "char"
                    self._error(f"Invalid char literal {lex}", node.token)
                    node.data_type = ERROR_TYPE
                    return ERROR_TYPE
                node.data_type = "String"
                return "String"
            return node.data_type or ERROR_TYPE

        if node.label == "Expression":
            if not node.children:
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            t = self._resolve_expr(node.children[0])
            node.data_type = t
            return t

        if node.label == "Primary":
            inner = _child(node, "Expression")
            if inner is not None:
                t = self._resolve_expr(inner)
            elif node.children:
                t = self._resolve_expr(node.children[0])
            else:
                t = ERROR_TYPE
            node.data_type = t
            return t

        if node.label == "Unary":
            t = self._check_unary(node)
            node.data_type = t
            return t

        if node.label in _BINARY_LABELS:
            t = self._check_binary(node)
            node.data_type = t
            return t

        if node.label == "Postfix":
            return self._resolve_postfix(node)

        for child in node.children:
            self._resolve_expr(child)
        return node.data_type or ERROR_TYPE

    def _check_unary(self, node: ParseNode) -> str:
        if len(node.children) < 2 or node.children[0].token is None:
            return ERROR_TYPE
        op_tok = node.children[0].token
        operand_type = self._resolve_expr(node.children[1])
        if operand_type == ERROR_TYPE:
            return ERROR_TYPE
        if op_tok.lexeme == "!":
            if operand_type != "boolean":
                self._error(
                    f"Logical operator '!' requires a boolean operand, but found {operand_type}",
                    op_tok,
                )
                return ERROR_TYPE
            return "boolean"
        if operand_type not in _NUMERIC_TYPES:
            self._error(
                f"Unary operator '{op_tok.lexeme}' requires a numeric operand, but found {operand_type}",
                op_tok,
            )
            return ERROR_TYPE
        return operand_type

    def _check_binary(self, node: ParseNode) -> str:
        if len(node.children) < 3 or node.children[1].token is None:
            return ERROR_TYPE
        left_type = self._resolve_expr(node.children[0])
        op_tok = node.children[1].token
        right_type = self._resolve_expr(node.children[2])
        op = op_tok.lexeme

        if left_type == ERROR_TYPE or right_type == ERROR_TYPE:
            return ERROR_TYPE

        if node.label in ("Additive", "Multiplicative"):
            if left_type not in _NUMERIC_TYPES or right_type not in _NUMERIC_TYPES:
                self._error(
                    f"Arithmetic operator '{op}' requires numeric operands, "
                    f"but found {left_type} and {right_type}",
                    op_tok,
                )
                return ERROR_TYPE
            return "float" if "float" in (left_type, right_type) else "int"

        if node.label == "Relational":
            if left_type not in _NUMERIC_TYPES or right_type not in _NUMERIC_TYPES:
                self._error(
                    f"Comparison operator '{op}' requires numeric operands, "
                    f"but found {left_type} and {right_type}",
                    op_tok,
                )
                return ERROR_TYPE
            return "boolean"

        if node.label == "Equality":
            if not (is_compatible(left_type, right_type) or is_compatible(right_type, left_type)):
                self._error(
                    f"Comparison operator '{op}' requires compatible operands, "
                    f"but found {left_type} and {right_type}",
                    op_tok,
                )
                return ERROR_TYPE
            return "boolean"

        # LogicalAnd / LogicalOr
        if left_type != "boolean" or right_type != "boolean":
            self._error(
                f"Logical operator '{op}' requires boolean operands, "
                f"but found {left_type} and {right_type}",
                op_tok,
            )
            return ERROR_TYPE
        return "boolean"

    def _resolve_postfix(self, node: ParseNode) -> str:
        inner = node.children[0]
        op = node.children[1] if len(node.children) > 1 else None
        op_type = op.token.type if op is not None and op.token is not None else None

        if op_type is TokenType.LPAR:
            callee = self._callee_identifier(inner)
            method_entry: SymbolEntry | None = None
            call_tok: Token | None = None
            if callee is not None and callee.token is not None:
                tok = callee.token
                call_tok = tok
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
                call_tok = _first_token(inner)
                if method_entry is not None and getattr(method_entry, "kind", None) != "method":
                    method_entry = None

            arg_list = _child(node, "ArgList")
            arg_exprs = _children(arg_list, "Expression") if arg_list is not None else []
            arg_types = [self._resolve_expr(arg) for arg in arg_exprs]

            if method_entry is None:
                node.data_type = ERROR_TYPE
                return ERROR_TYPE

            ret_type = method_entry.return_type or "void"
            node.symbol = method_entry
            node.data_type = ret_type

            expected = method_entry.param_types
            if len(arg_types) != len(expected):
                self._error(
                    f"Method '{method_entry.name}' expects {len(expected)} argument(s), "
                    f"but got {len(arg_types)}",
                    call_tok,
                )
            else:
                for idx, (exp_type, act_type) in enumerate(zip(expected, arg_types), start=1):
                    if not is_compatible(exp_type, act_type):
                        self._error(
                            f"Argument {idx} of method '{method_entry.name}' "
                            f"expects {exp_type}, but found {act_type}",
                            _first_token(arg_exprs[idx - 1]) or call_tok,
                        )
            return ret_type

        elif op_type is TokenType.LSQU:
            arr_type = self._resolve_expr(inner)
            idx_expr = _child(node, "Expression")
            idx_type = self._resolve_expr(idx_expr) if idx_expr is not None else ERROR_TYPE
            if idx_type != "int" and idx_type != ERROR_TYPE:
                self._error(
                    f"Array index must be of type int, but found {idx_type}",
                    _first_token(idx_expr) if idx_expr is not None else _first_token(inner),
                )
            if arr_type == ERROR_TYPE:
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            if not arr_type.endswith("[]"):
                self._error(
                    f"Indexing applied to non-array type {arr_type}",
                    _first_token(inner),
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            elem_type = arr_type[:-2]
            node.data_type = elem_type
            return elem_type

        elif op_type is TokenType.DOT:
            self._resolve_expr(inner)
            member = node.children[2] if len(node.children) > 2 else None
            self._resolve_member(inner, member, node)
            if member is not None and member.data_type is not None:
                node.data_type = member.data_type
                return member.data_type
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        else:
            last_type = ERROR_TYPE
            for child in node.children:
                last_type = self._resolve_expr(child)
            node.data_type = last_type
            return last_type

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


    # ==================================================================
    # MEMBER 5 SECTION: type inference and type checking (Youssef Nasr)

    def _check_types(self, node: ParseNode) -> None:
        if node.token is not None:
            return
        label = node.label
        if label == "Expression":
            self._type_of(node)
        elif label in ("VarDecl", "FieldDecl"):
            self._check_declaration(node)
        elif label == "AssignStmt":
            self._check_assignment(node)
        elif label in ("IfStmt", "WhileStmt", "ForStmt"):
            self._check_control(node)
        elif label == "ReturnStmt":
            self._check_return(node)
        elif label == "MethodDecl":
            self._check_method(node)
        else:
            for child in node.children:
                self._check_types(child)

    def _mismatch(self, what: str, target: str, value: str, expr: ParseNode) -> None:
        if not self._assignable(target, value):
            self._error(
                f"Type mismatch: {what} is declared as {target}, "
                f"but a {value} value was provided",
                _first_token(expr),
            )

    def _assignable(self, target: str, value: str) -> bool:
        base = target.removesuffix("[]")
        # An unknown type name was already reported by Member 4.
        if base not in _PRIMITIVE_NAMES and base not in self.symtab.class_scopes:
            return True
        return is_compatible(target, value)

    def _check_declaration(self, node: ParseNode) -> None:
        init = _child(node, "Expression")
        name = _child(node, "IDENTIFIER")
        if init is None or name is None or name.token is None:
            return
        target = self._type_string(_child(node, "Type"))
        self._mismatch(f"Variable '{name.token.lexeme}'", target, self._type_of(init), init)

    def _check_assignment(self, node: ParseNode) -> None:
        name = _child(node, "IDENTIFIER")
        exprs = _children(node, "Expression")
        target = name.data_type or ERROR_TYPE
        if name.symbol is not None and name.symbol.kind == "class":
            self._error(f"Cannot assign to class '{name.token.lexeme}'", name.token)
            target = ERROR_TYPE
        if len(exprs) == 2:  # name[index] = value
            target = self._element_type(target, name.token, exprs[0])
        value = self._type_of(exprs[-1])
        self._mismatch(f"Variable '{name.token.lexeme}'", target, value, exprs[-1])

    def _element_type(self, array_type: str, tok: Token | None, index: ParseNode) -> str:
        index_type = self._type_of(index)
        if index_type not in ("int", ERROR_TYPE):
            self._error(
                f"Array index must be of type int, found {index_type}", _first_token(index)
            )
        if array_type == ERROR_TYPE:
            return ERROR_TYPE
        if not array_type.endswith("[]"):
            self._error(f"Indexing applied to non-array type {array_type}", tok)
            return ERROR_TYPE
        return array_type[:-2]

    def _check_control(self, node: ParseNode) -> None:
        keyword = node.children[0].token.lexeme
        for child in node.children:
            if child.label == "Expression":  # the condition
                found = self._type_of(child)
                if found not in ("boolean", ERROR_TYPE):
                    self._error(
                        f"Condition in '{keyword}' statement must be of type boolean, "
                        f"found {found}",
                        _first_token(child),
                    )
            else:
                self._check_types(child)

    def _check_method(self, node: ParseNode) -> None:
        entry = self._decl_entries.get(id(node))
        body = _child(node, "Block")
        if entry is None or body is None:
            return
        self.current_method = entry
        self._check_types(body)
        if entry.return_type != "void" and not self._always_returns(body):
            holder = _child(node, "MethodName")
            self._error(
                f"Method '{entry.name}' must return a value on all paths",
                holder.children[0].token,
            )
        self.current_method = None

    def _check_return(self, node: ParseNode) -> None:
        keyword = node.children[0].token
        expr = _child(node, "Expression")
        value = self._type_of(expr) if expr is not None else None
        method = self.current_method
        if method is None:
            return
        expected = method.return_type
        if expected == "void":
            if expr is not None:
                self._error(f"Void method '{method.name}' must not return a value", keyword)
        elif value is None:
            self._error(f"Method '{method.name}' must return a {expected} value", keyword)
        elif not self._assignable(expected, value):
            self._error(
                f"Return type mismatch: method '{method.name}' returns {expected}, "
                f"but found {value}",
                _first_token(expr),
            )

    def _always_returns(self, node: ParseNode) -> bool:
        if node.label == "ReturnStmt":
            return True
        if node.label == "IfStmt":
            branches = _children(node, "Statement")
            return len(branches) == 2 and all(self._always_returns(b) for b in branches)
        if node.label in ("Block", "StmtList", "Statement"):
            return any(self._always_returns(c) for c in node.children)
        return False

    # -- expression inference -------------------------------------------

    def _type_of(self, node: ParseNode, as_object: bool = False) -> str:
        """Infer, store and return the type of an expression node.

        as_object is True for the left side of '.', where a class name is legal.
        """
        if node.token is not None:
            return self._leaf_type(node, as_object)
        kids = node.children
        if node.label == "Unary":
            result = self._unary_type(kids[0].token, self._type_of(kids[1]))
        elif node.label == "Postfix":
            result = self._postfix_type(node)
        elif node.label == "Primary" and len(kids) == 3:  # ( Expression )
            result = self._type_of(kids[1], as_object)
        elif len(kids) == 3:  # binary operator
            result = self._binary_type(kids[1].token, self._type_of(kids[0]), self._type_of(kids[2]))
        else:  # Expression / Primary wrapper
            result = self._type_of(kids[0], as_object)
            node.symbol = kids[0].symbol
        node.data_type = result
        return result

    def _leaf_type(self, node: ParseNode, as_object: bool) -> str:
        tok = node.token
        if tok.type is TokenType.NUMBER:
            node.data_type = "float" if "." in tok.lexeme else "int"
        elif tok.type is TokenType.BOOLEAN:
            node.data_type = "boolean"
        elif tok.type is TokenType.STRING:
            if tok.lexeme[0] == '"':
                node.data_type = "String"
            else:
                body = tok.lexeme[1:-1]
                if len(body) == 1 or (len(body) == 2 and body[0] == "\\"):
                    node.data_type = "char"
                else:
                    self._error(f"Invalid char literal {tok.lexeme}", tok)
                    node.data_type = ERROR_TYPE
        elif node.symbol is not None and node.symbol.kind == "class" and not as_object:
            self._error(f"'{tok.lexeme}' is a class, not a value", tok)
            node.data_type = ERROR_TYPE
        return node.data_type or ERROR_TYPE

    def _unary_type(self, op: Token, operand: str) -> str:
        if operand == ERROR_TYPE:
            return ERROR_TYPE
        allowed = ("boolean",) if op.lexeme == "!" else ("int", "float")
        if operand not in allowed:
            self._error(f"Operator '{op.lexeme}' cannot be applied to {operand}", op)
            return ERROR_TYPE
        return operand

    def _binary_type(self, op: Token, left: str, right: str) -> str:
        if ERROR_TYPE in (left, right):
            return ERROR_TYPE
        numeric = {left, right} <= {"int", "float"}
        if op.type is TokenType.MATHOP:
            ok = numeric
            result = "float" if "float" in (left, right) else "int"
        elif op.lexeme in ("&&", "||"):
            ok = left == right == "boolean"
            result = "boolean"
        elif op.lexeme in ("==", "!="):
            ok = "void" not in (left, right) and (
                is_compatible(left, right) or is_compatible(right, left)
            )
            result = "boolean"
        else:  # < <= > >=
            ok = numeric
            result = "boolean"
        if not ok:
            self._error(f"Operator '{op.lexeme}' cannot be applied to {left} and {right}", op)
            return ERROR_TYPE
        return result

    def _postfix_type(self, node: ParseNode) -> str:
        inner, op = node.children[0], node.children[1].token
        if op.type is TokenType.DOT:
            return self._member_type(node, inner, node.children[2])
        if op.type is TokenType.LSQU:
            return self._element_type(self._type_of(inner), op, node.children[2])
        return self._call_type(node, inner, node.children[2], op)

    def _member_type(self, node: ParseNode, obj: ParseNode, member: ParseNode) -> str:
        obj_type = self._type_of(obj, as_object=True)
        if obj_type == ERROR_TYPE:
            return ERROR_TYPE
        tok = member.token
        if obj_type not in self.symtab.class_scopes:
            self._error(f"Type {obj_type} has no member '{tok.lexeme}'", tok)
            return ERROR_TYPE
        found = self.symtab.lookup_in_class(obj_type, tok.lexeme)
        if found is None:
            if member.data_type != ERROR_TYPE:  # not reported by Member 4 yet
                self._error(f"Class '{obj_type}' has no member '{tok.lexeme}'", tok)
            return ERROR_TYPE
        member.symbol = node.symbol = found
        member.data_type = found.return_type if found.kind == "method" else found.data_type
        return member.data_type

    def _call_type(self, node: ParseNode, callee: ParseNode, args: ParseNode, paren: Token) -> str:
        leaf = self._callee_identifier(callee)
        if leaf is not None:  # f(...)
            method = leaf.symbol
            callee.data_type = leaf.data_type
        else:  # obj.f(...)
            self._type_of(callee)
            method = callee.symbol
        values = _children(args, "Expression")
        found = [self._type_of(v) for v in values]

        if method is None or method.kind != "method":
            # Undeclared names were already reported; a field is not callable.
            if method is not None and leaf is None:
                self._error(f"'{method.name}' is not a method", paren)
            return ERROR_TYPE
        node.symbol = method
        expected = method.param_types
        if len(found) != len(expected):
            self._error(
                f"Method '{method.name}' expects {len(expected)} argument(s), "
                f"but got {len(found)}",
                paren,
            )
        else:
            for i, (want, got, value) in enumerate(zip(expected, found, values), 1):
                if not self._assignable(want, got):
                    self._error(
                        f"Argument {i} of method '{method.name}' must be {want}, found {got}",
                        _first_token(value),
                    )
        return method.return_type


def is_compatible(target: str, value: str) -> bool:
    """Same type, or int widened to float. ERROR_TYPE matches anything."""
    if ERROR_TYPE in (target, value):
        return True
    return target == value or (target == "float" and value == "int")


def analyze(tree: ParseNode) -> tuple[ParseNode, SymbolTable, list[str]]:
    """Run semantic analysis. Returns (annotated_tree, symbol_table, semantic_errors)."""
    analyzer = SemanticAnalyzer()
    annotated = analyzer.analyze(tree)
    return annotated, analyzer.symtab, analyzer.errors