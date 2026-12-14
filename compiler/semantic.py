"""Phase 3: Semantic Analyzer for Mini Java.

Input:  Parse Tree (ParseNode) produced by Phase 2 (compiler/parser.py).
Processing:
  1. Pass 1: Registers all classes, fields, and methods in the hierarchical
             Symbol Table, checking for duplicate declarations and verifying
             that at least one class defines 'public static void main'.
  2. Pass 2: Checks field initializers and method bodies for:
             - Declaration before use and scope rules
             - Redeclaration (with legal field shadowing by locals)
             - Method existence and argument count/type matching
             - Literal, declaration, assignment, operator, condition,
               return type/path, and array index type checking
             - Annotates Parse Tree nodes with data_type and symbol links
             - Uses special 'error' type to prevent cascading error messages
Output: (symbol_table, annotated_tree, errors)
"""
from __future__ import annotations

from compiler.lexer import Token, TokenType
from compiler.parse_tree import ParseNode
from compiler.symbol_table import Scope, SymbolEntry, SymbolTable

ERROR_TYPE = "error"
NUMERIC_TYPES = {"int", "float"}


def is_compatible(target_type: str, value_type: str) -> bool:
    """Check if value_type can be assigned/passed to target_type.

    Compatible means identical types, or widening int -> float.
    The special ERROR_TYPE is compatible with everything to prevent cascading errors.
    """
    if target_type == ERROR_TYPE or value_type == ERROR_TYPE:
        return True
    if target_type == value_type:
        return True
    if target_type == "float" and value_type == "int":
        return True
    return False


class SemanticAnalyzer:
    """Walks the Phase 2 Parse Tree to enforce Mini Java semantic rules."""

    def __init__(self, parse_tree: ParseNode) -> None:
        self.tree = parse_tree
        self.symtab = SymbolTable()
        self.errors: list[str] = []
        self.current_class: str | None = None
        self.current_method: SymbolEntry | None = None
        self.current_method_scope: Scope | None = None
        self.has_main_entry = False

    def analyze(self) -> tuple[SymbolTable, ParseNode, list[str]]:
        class_nodes = [c for c in self.tree.children if c.label == "ClassDecl"]

        # Pass 1: Register all classes and their fields/methods
        for cls_node in class_nodes:
            self._register_class(cls_node)

        if class_nodes and not self.has_main_entry:
            first_tok = self._first_token(class_nodes[0])
            line = first_tok.line if first_tok else 1
            col = first_tok.column if first_tok else 1
            self._error(
                f"Missing entry-point method 'public static void main' in program at line {line}, column {col}."
            )

        # Pass 2: Check field initializers and method bodies
        for cls_node in class_nodes:
            self._check_class(cls_node)

        return self.symtab, self.tree, self.errors

    # ------------------------------------------------------------------
    # Error reporting and ParseNode extraction helpers
    # ------------------------------------------------------------------

    def _error(self, message: str) -> None:
        self.errors.append(f"Semantic Error: {message}")

    def _first_token(self, node: ParseNode) -> Token | None:
        if node.token is not None:
            return node.token
        for child in node.children:
            tok = self._first_token(child)
            if tok is not None:
                return tok
        return None

    def _extract_type_str(self, type_node: ParseNode) -> str:
        """Convert a Type or ReturnType ParseNode into a type string (e.g., 'int', 'String[]')."""
        if type_node.label == "ReturnType":
            if type_node.children and type_node.children[0].label == "Type":
                return self._extract_type_str(type_node.children[0])
            if type_node.children and type_node.children[0].token is not None:
                return type_node.children[0].token.lexeme  # 'void'
            return ERROR_TYPE

        parts = [c.token.lexeme for c in type_node.children if c.token is not None]
        return "".join(parts) if parts else ERROR_TYPE

    def _extract_modifiers(self, mod_node: ParseNode) -> list[str]:
        return [c.token.lexeme for c in mod_node.children if c.token is not None]

    def _find_child(self, node: ParseNode, label: str) -> ParseNode | None:
        for child in node.children:
            if child.label == label:
                return child
        return None

    def _find_token_child(self, node: ParseNode, token_type: TokenType) -> ParseNode | None:
        for child in node.children:
            if child.token is not None and child.token.type is token_type:
                return child
        return None

    # ------------------------------------------------------------------
    # Pass 1: Register classes, fields, and methods
    # ------------------------------------------------------------------

    def _register_class(self, cls_node: ParseNode) -> None:
        name_leaf = self._find_token_child(cls_node, TokenType.IDENTIFIER)
        if name_leaf is None or name_leaf.token is None:
            return
        tok = name_leaf.token
        class_name = tok.lexeme

        cls_entry = SymbolEntry(
            name=class_name,
            kind="class",
            data_type=class_name,
            scope_name=self.symtab.current_scope.name,
            line=tok.line,
            column=tok.column,
        )
        existing = self.symtab.define(cls_entry)
        if existing is not None:
            self._error(
                f"Class '{class_name}' is already declared at line {tok.line}, column {tok.column} "
                f"(first declared at line {existing.line})."
            )
        name_leaf.symbol = existing or cls_entry
        name_leaf.data_type = class_name

        cls_scope = self.symtab.enter_scope(f"class {class_name}")
        if class_name not in self.symtab.class_scopes:
            self.symtab.class_scopes[class_name] = cls_scope

        member_list = self._find_child(cls_node, "MemberList")
        if member_list is not None:
            for member in member_list.children:
                if member.label == "FieldDecl":
                    self._register_field(member)
                elif member.label == "MethodDecl":
                    self._register_method(member)

        self.symtab.exit_scope()

    def _register_field(self, field_node: ParseNode) -> None:
        mod_node = self._find_child(field_node, "Modifiers")
        type_node = self._find_child(field_node, "Type")
        name_leaf = self._find_token_child(field_node, TokenType.IDENTIFIER)
        if type_node is None or name_leaf is None or name_leaf.token is None:
            return

        tok = name_leaf.token
        field_type = self._extract_type_str(type_node)
        modifiers = self._extract_modifiers(mod_node) if mod_node else []

        entry = SymbolEntry(
            name=tok.lexeme,
            kind="field",
            data_type=field_type,
            scope_name=self.symtab.current_scope.name,
            line=tok.line,
            column=tok.column,
            modifiers=modifiers,
        )
        existing = self.symtab.define(entry)
        if existing is not None:
            self._error(
                f"Field '{tok.lexeme}' is already declared in this class at line {tok.line}, column {tok.column} "
                f"(first declared at line {existing.line})."
            )
        name_leaf.symbol = existing or entry
        name_leaf.data_type = field_type

    def _register_method(self, method_node: ParseNode) -> None:
        mod_node = self._find_child(method_node, "Modifiers")
        ret_node = self._find_child(method_node, "ReturnType")
        name_wrapper = self._find_child(method_node, "MethodName")
        param_list = self._find_child(method_node, "ParamList")

        if ret_node is None or name_wrapper is None or not name_wrapper.children:
            return
        name_leaf = name_wrapper.children[0]
        if name_leaf.token is None:
            return

        tok = name_leaf.token
        ret_type = self._extract_type_str(ret_node)
        modifiers = self._extract_modifiers(mod_node) if mod_node else []

        param_types: list[str] = []
        if param_list is not None:
            for child in param_list.children:
                if child.label == "Param":
                    p_type_node = self._find_child(child, "Type")
                    if p_type_node is not None:
                        param_types.append(self._extract_type_str(p_type_node))

        entry = SymbolEntry(
            name=tok.lexeme,
            kind="method",
            data_type=ret_type,
            scope_name=self.symtab.current_scope.name,
            line=tok.line,
            column=tok.column,
            param_types=param_types,
            return_type=ret_type,
            modifiers=modifiers,
        )
        existing = self.symtab.define(entry)
        if existing is not None:
            self._error(
                f"Method '{tok.lexeme}' is already declared in this class at line {tok.line}, column {tok.column} "
                f"(first declared at line {existing.line})."
            )
        name_leaf.symbol = existing or entry
        name_leaf.data_type = ret_type

        if tok.lexeme == "main" and ret_type == "void" and "public" in modifiers and "static" in modifiers:
            self.has_main_entry = True

    # ------------------------------------------------------------------
    # Pass 2: Check class members (field initializers and method bodies)
    # ------------------------------------------------------------------

    def _check_class(self, cls_node: ParseNode) -> None:
        name_leaf = self._find_token_child(cls_node, TokenType.IDENTIFIER)
        if name_leaf is None or name_leaf.token is None:
            return
        class_name = name_leaf.token.lexeme
        cls_scope = self.symtab.class_scopes.get(class_name)
        if cls_scope is None:
            return

        prev_scope = self.symtab.current_scope
        self.symtab.current_scope = cls_scope
        self.current_class = class_name

        member_list = self._find_child(cls_node, "MemberList")
        if member_list is not None:
            for member in member_list.children:
                if member.label == "FieldDecl":
                    self._check_field_initializer(member)
                elif member.label == "MethodDecl":
                    self._check_method(member)

        self.current_class = None
        self.symtab.current_scope = prev_scope

    def _check_field_initializer(self, field_node: ParseNode) -> None:
        type_node = self._find_child(field_node, "Type")
        name_leaf = self._find_token_child(field_node, TokenType.IDENTIFIER)
        expr_node = self._find_child(field_node, "Expression")
        if type_node is None or name_leaf is None or name_leaf.token is None or expr_node is None:
            return

        declared_type = self._extract_type_str(type_node)
        expr_type = self._check_expression(expr_node)
        if not is_compatible(declared_type, expr_type):
            expr_tok = self._first_token(expr_node) or name_leaf.token
            self._error(
                f"Type mismatch at line {expr_tok.line}, column {expr_tok.column}. "
                f"Field '{name_leaf.token.lexeme}' is declared as {declared_type}, "
                f"but a {expr_type} value was provided."
            )

    def _check_method(self, method_node: ParseNode) -> None:
        name_wrapper = self._find_child(method_node, "MethodName")
        param_list = self._find_child(method_node, "ParamList")
        block = self._find_child(method_node, "Block")
        if name_wrapper is None or not name_wrapper.children or name_wrapper.children[0].token is None:
            return

        method_tok = name_wrapper.children[0].token
        method_entry = self.symtab.lookup_current(method_tok.lexeme)
        if method_entry is None:
            return

        method_scope = self.symtab.enter_scope(f"method {method_tok.lexeme}")
        self.current_method = method_entry
        self.current_method_scope = method_scope

        # Define parameters in the method scope
        if param_list is not None:
            for child in param_list.children:
                if child.label == "Param":
                    p_type_node = self._find_child(child, "Type")
                    p_name_leaf = self._find_token_child(child, TokenType.IDENTIFIER)
                    if p_type_node is None or p_name_leaf is None or p_name_leaf.token is None:
                        continue
                    p_tok = p_name_leaf.token
                    p_type = self._extract_type_str(p_type_node)
                    p_entry = SymbolEntry(
                        name=p_tok.lexeme,
                        kind="parameter",
                        data_type=p_type,
                        scope_name=method_scope.name,
                        line=p_tok.line,
                        column=p_tok.column,
                    )
                    existing = self.symtab.define(p_entry)
                    if existing is not None:
                        self._error(
                            f"Parameter '{p_tok.lexeme}' is already declared in this scope "
                            f"at line {p_tok.line}, column {p_tok.column} (first declared at line {existing.line})."
                        )
                    p_name_leaf.symbol = existing or p_entry
                    p_name_leaf.data_type = p_type

        if block is not None:
            stmt_list = self._find_child(block, "StmtList")
            if stmt_list is not None:
                for stmt in stmt_list.children:
                    self._check_statement(stmt)

            # Non-void methods must return a value on all execution paths
            if method_entry.return_type and method_entry.return_type != "void":
                if not self._block_definitely_returns(block):
                    self._error(
                        f"Non-void method '{method_tok.lexeme}' (return type {method_entry.return_type}) "
                        f"at line {method_tok.line}, column {method_tok.column} must return a value on all paths."
                    )

        self.current_method = None
        self.current_method_scope = None
        self.symtab.exit_scope()

    def _block_definitely_returns(self, node: ParseNode) -> bool:
        """Check if a block or statement guarantees a return on all control paths."""
        if node.label == "ReturnStmt":
            return True
        if node.label == "Block":
            stmt_list = self._find_child(node, "StmtList")
            if stmt_list is None:
                return False
            return any(self._block_definitely_returns(s) for s in stmt_list.children)
        if node.label == "IfStmt":
            # Only guarantees return if both 'if' and 'else' branches exist and return
            has_else = any(c.token is not None and c.token.type is TokenType.ELSE for c in node.children)
            if not has_else:
                return False
            stmts = [
                c for c in node.children
                if c.label in ("Block", "IfStmt", "WhileStmt", "ForStmt", "ReturnStmt", "VarDecl", "AssignStmt", "ExprStmt")
            ]
            if len(stmts) >= 2:
                return self._block_definitely_returns(stmts[0]) and self._block_definitely_returns(stmts[1])
        return False

    # ------------------------------------------------------------------
    # Statements and Scopes
    # ------------------------------------------------------------------

    def _find_local_redeclaration(self, name: str) -> SymbolEntry | None:
        """Check if a local variable or parameter with 'name' already exists in the current method.

        A local variable may shadow a class field, but may NOT redeclare a parameter
        or another local variable in the same method or enclosing block.
        """
        scope: Scope | None = self.symtab.current_scope
        while scope is not None:
            existing = scope.lookup_local(name)
            if existing is not None:
                return existing
            if scope is self.current_method_scope:
                break
            scope = scope.parent
        return None

    def _check_statement(self, stmt: ParseNode) -> None:
        label = stmt.label
        if label == "VarDecl":
            self._check_var_decl(stmt)
        elif label == "AssignStmt":
            self._check_assign_stmt(stmt)
        elif label == "ExprStmt":
            expr = self._find_child(stmt, "Expression")
            if expr is not None:
                self._check_expression(expr)
        elif label == "ReturnStmt":
            self._check_return_stmt(stmt)
        elif label == "Block":
            tok = self._first_token(stmt)
            line = tok.line if tok else 0
            self.symtab.enter_scope(f"block@line{line}")
            stmt_list = self._find_child(stmt, "StmtList")
            if stmt_list is not None:
                for inner in stmt_list.children:
                    self._check_statement(inner)
            self.symtab.exit_scope()
        elif label == "IfStmt":
            self._check_if_stmt(stmt)
        elif label == "WhileStmt":
            self._check_while_stmt(stmt)
        elif label == "ForStmt":
            self._check_for_stmt(stmt)

    def _check_var_decl(self, decl: ParseNode) -> None:
        type_node = self._find_child(decl, "Type")
        name_leaf = self._find_token_child(decl, TokenType.IDENTIFIER)
        expr_node = self._find_child(decl, "Expression")
        if type_node is None or name_leaf is None or name_leaf.token is None:
            return

        tok = name_leaf.token
        declared_type = self._extract_type_str(type_node)

        # Check initializer before defining variable so 'int x = x;' catches undeclared x
        if expr_node is not None:
            expr_type = self._check_expression(expr_node)
            if not is_compatible(declared_type, expr_type):
                expr_tok = self._first_token(expr_node) or tok
                self._error(
                    f"Type mismatch at line {expr_tok.line}, column {expr_tok.column}. "
                    f"Variable '{tok.lexeme}' is declared as {declared_type}, "
                    f"but a {expr_type} value was provided."
                )

        existing = self._find_local_redeclaration(tok.lexeme)
        if existing is not None:
            self._error(
                f"Variable '{tok.lexeme}' is already declared in this scope at line {tok.line}, column {tok.column} "
                f"(first declared at line {existing.line})."
            )
            name_leaf.symbol = existing
            name_leaf.data_type = declared_type
            return

        entry = SymbolEntry(
            name=tok.lexeme,
            kind="variable",
            data_type=declared_type,
            scope_name=self.symtab.current_scope.name,
            line=tok.line,
            column=tok.column,
        )
        self.symtab.define(entry)
        name_leaf.symbol = entry
        name_leaf.data_type = declared_type

    def _check_assign_stmt(self, stmt: ParseNode) -> None:
        target = self._find_child(stmt, "Target")
        expr_node = self._find_child(stmt, "Expression")
        if target is None or expr_node is None:
            return

        name_leaf = self._find_token_child(target, TokenType.IDENTIFIER)
        if name_leaf is None or name_leaf.token is None:
            return

        tok = name_leaf.token
        entry = self.symtab.lookup(tok.lexeme)
        rhs_type = self._check_expression(expr_node)

        if entry is None or entry.kind in ("class", "method"):
            self._error(f"Undeclared variable '{tok.lexeme}' at line {tok.line}, column {tok.column}.")
            name_leaf.data_type = ERROR_TYPE
            return

        name_leaf.symbol = entry
        name_leaf.data_type = entry.data_type
        target_type = entry.data_type

        # Check array indexing on LHS: arr[index] = rhs
        index_expr = self._find_child(target, "Expression")
        if index_expr is not None:
            idx_type = self._check_expression(index_expr)
            if idx_type != "int" and idx_type != ERROR_TYPE:
                idx_tok = self._first_token(index_expr) or tok
                self._error(
                    f"Array index must be of type int at line {idx_tok.line}, column {idx_tok.column}, "
                    f"but found {idx_type}."
                )
            if not target_type.endswith("[]"):
                self._error(
                    f"Variable '{tok.lexeme}' of type {target_type} is not an array "
                    f"at line {tok.line}, column {tok.column}."
                )
                target_type = ERROR_TYPE
            else:
                target_type = target_type[:-2]

        target.data_type = target_type
        if not is_compatible(target_type, rhs_type):
            rhs_tok = self._first_token(expr_node) or tok
            self._error(
                f"Type mismatch at line {rhs_tok.line}, column {rhs_tok.column}. "
                f"Variable '{tok.lexeme}' is declared as {target_type}, "
                f"but a {rhs_type} value was provided."
            )

    def _check_return_stmt(self, stmt: ParseNode) -> None:
        if self.current_method is None:
            return
        ret_tok = self._first_token(stmt)
        line = ret_tok.line if ret_tok else 1
        col = ret_tok.column if ret_tok else 1
        expected = self.current_method.return_type or "void"
        expr_node = self._find_child(stmt, "Expression")

        if expected == "void":
            if expr_node is not None:
                self._check_expression(expr_node)
                self._error(
                    f"Void method '{self.current_method.name}' must not return a value at line {line}, column {col}."
                )
        else:
            if expr_node is None:
                self._error(
                    f"Method '{self.current_method.name}' must return a value of type {expected} "
                    f"at line {line}, column {col}."
                )
            else:
                actual = self._check_expression(expr_node)
                if not is_compatible(expected, actual):
                    expr_tok = self._first_token(expr_node) or ret_tok
                    e_line = expr_tok.line if expr_tok else line
                    e_col = expr_tok.column if expr_tok else col
                    self._error(
                        f"Return type mismatch at line {e_line}, column {e_col}. "
                        f"Method '{self.current_method.name}' expects {expected}, but found {actual}."
                    )

    def _check_if_stmt(self, stmt: ParseNode) -> None:
        cond = self._find_child(stmt, "Expression")
        if cond is not None:
            cond_type = self._check_expression(cond)
            if cond_type != "boolean" and cond_type != ERROR_TYPE:
                tok = self._first_token(cond)
                line = tok.line if tok else 1
                col = tok.column if tok else 1
                self._error(
                    f"Condition in 'if' statement must be of type boolean at line {line}, column {col}, "
                    f"but found {cond_type}."
                )

        for child in stmt.children:
            if child.label in ("Block", "IfStmt", "WhileStmt", "ForStmt", "ReturnStmt", "VarDecl", "AssignStmt", "ExprStmt"):
                self._check_statement(child)

    def _check_while_stmt(self, stmt: ParseNode) -> None:
        cond = self._find_child(stmt, "Expression")
        if cond is not None:
            cond_type = self._check_expression(cond)
            if cond_type != "boolean" and cond_type != ERROR_TYPE:
                tok = self._first_token(cond)
                line = tok.line if tok else 1
                col = tok.column if tok else 1
                self._error(
                    f"Condition in 'while' statement must be of type boolean at line {line}, column {col}, "
                    f"but found {cond_type}."
                )

        for child in stmt.children:
            if child.label in ("Block", "IfStmt", "WhileStmt", "ForStmt", "ReturnStmt", "VarDecl", "AssignStmt", "ExprStmt"):
                self._check_statement(child)

    def _check_for_stmt(self, stmt: ParseNode) -> None:
        tok = self._first_token(stmt)
        line = tok.line if tok else 0
        # For-loop has its own scope so loop variables are not visible after the loop
        self.symtab.enter_scope(f"for@line{line}")

        for_init = self._find_child(stmt, "ForInit")
        if for_init is not None:
            for child in for_init.children:
                if child.label in ("VarDecl", "AssignStmt"):
                    self._check_statement(child)
                elif child.label == "Expression":
                    self._check_expression(child)

        cond = self._find_child(stmt, "Expression")
        if cond is not None:
            cond_type = self._check_expression(cond)
            if cond_type != "boolean" and cond_type != ERROR_TYPE:
                c_tok = self._first_token(cond)
                c_line = c_tok.line if c_tok else line
                c_col = c_tok.column if c_tok else 1
                self._error(
                    f"Condition in 'for' statement must be of type boolean at line {c_line}, column {c_col}, "
                    f"but found {cond_type}."
                )

        for_update = self._find_child(stmt, "ForUpdate")
        if for_update is not None:
            for child in for_update.children:
                if child.label == "AssignStmt":
                    self._check_statement(child)
                elif child.label == "Expression":
                    self._check_expression(child)

        for child in stmt.children:
            if child.label in ("Block", "IfStmt", "WhileStmt", "ForStmt", "ReturnStmt", "VarDecl", "AssignStmt", "ExprStmt"):
                self._check_statement(child)

        self.symtab.exit_scope()

    # ------------------------------------------------------------------
    # Expressions and Type Inference
    # ------------------------------------------------------------------

    def _check_expression(self, node: ParseNode) -> str:
        if node.label == "Expression":
            if not node.children:
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            t = self._check_expression(node.children[0])
            node.data_type = t
            return t

        if node.label == "ParenExpr":
            inner = self._find_child(node, "Expression")
            t = self._check_expression(inner) if inner else ERROR_TYPE
            node.data_type = t
            return t

        if node.label == "ErrorExpr":
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        if node.label == "NUMBER" and node.token is not None:
            t = "float" if "." in node.token.lexeme else "int"
            node.data_type = t
            return t

        if node.label == "BOOLEAN" and node.token is not None:
            node.data_type = "boolean"
            return "boolean"

        if node.label == "STRING" and node.token is not None:
            lex = node.token.lexeme
            if lex.startswith("'"):
                inner = lex[1:-1]
                # Valid char literal is a single char or a single escape sequence like '\n'
                if len(inner) == 1 or (len(inner) == 2 and inner.startswith("\\")):
                    node.data_type = "char"
                    return "char"
                self._error(
                    f"Invalid char literal {lex} at line {node.token.line}, column {node.token.column}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.data_type = "String"
            return "String"

        if node.label == "IDENTIFIER" and node.token is not None:
            tok = node.token
            entry = self.symtab.lookup(tok.lexeme)
            if entry is None:
                self._error(f"Undeclared variable '{tok.lexeme}' at line {tok.line}, column {tok.column}.")
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.symbol = entry
            node.data_type = entry.data_type
            return entry.data_type

        if node.label == "UnaryExpr":
            return self._check_unary(node)

        if node.label == "BinaryExpr":
            return self._check_binary(node)

        if node.label == "ArrayAccess":
            return self._check_array_access(node)

        if node.label == "MethodCall":
            return self._check_method_call(node)

        if node.label == "MemberAccess":
            return self._check_member_access(node)

        node.data_type = ERROR_TYPE
        return ERROR_TYPE

    def _check_unary(self, node: ParseNode) -> str:
        if len(node.children) < 2 or node.children[0].token is None:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE
        op_tok = node.children[0].token
        operand_type = self._check_expression(node.children[1])
        if operand_type == ERROR_TYPE:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        if op_tok.lexeme == "!":
            if operand_type != "boolean":
                self._error(
                    f"Logical operator '!' requires a boolean operand at line {op_tok.line}, column {op_tok.column}, "
                    f"but found {operand_type}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.data_type = "boolean"
            return "boolean"

        # Unary + or -
        if operand_type not in NUMERIC_TYPES:
            self._error(
                f"Unary operator '{op_tok.lexeme}' requires a numeric operand at line {op_tok.line}, column {op_tok.column}, "
                f"but found {operand_type}."
            )
            node.data_type = ERROR_TYPE
            return ERROR_TYPE
        node.data_type = operand_type
        return operand_type

    def _check_binary(self, node: ParseNode) -> str:
        if len(node.children) < 3 or node.children[1].token is None:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        left_type = self._check_expression(node.children[0])
        op_tok = node.children[1].token
        right_type = self._check_expression(node.children[2])
        op = op_tok.lexeme

        if left_type == ERROR_TYPE or right_type == ERROR_TYPE:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        # Arithmetic operators: +, -, *, /, %
        if op in ("+", "-", "*", "/", "%"):
            if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                self._error(
                    f"Arithmetic operator '{op}' requires numeric operands at line {op_tok.line}, column {op_tok.column}, "
                    f"but found {left_type} and {right_type}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            result = "float" if ("float" in (left_type, right_type)) else "int"
            node.data_type = result
            return result

        # Relational operators: <, <=, >, >=
        if op in ("<", "<=", ">", ">="):
            if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                self._error(
                    f"Comparison operator '{op}' requires numeric operands at line {op_tok.line}, column {op_tok.column}, "
                    f"but found {left_type} and {right_type}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.data_type = "boolean"
            return "boolean"

        # Equality operators: ==, !=
        if op in ("==", "!="):
            if not (is_compatible(left_type, right_type) or is_compatible(right_type, left_type)):
                self._error(
                    f"Comparison operator '{op}' requires compatible operands at line {op_tok.line}, column {op_tok.column}, "
                    f"but found {left_type} and {right_type}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.data_type = "boolean"
            return "boolean"

        # Logical operators: &&, ||
        if op in ("&&", "||"):
            if left_type != "boolean" or right_type != "boolean":
                self._error(
                    f"Logical operator '{op}' requires boolean operands at line {op_tok.line}, column {op_tok.column}, "
                    f"but found {left_type} and {right_type}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            node.data_type = "boolean"
            return "boolean"

        node.data_type = ERROR_TYPE
        return ERROR_TYPE

    def _check_array_access(self, node: ParseNode) -> str:
        arr_node = node.children[0]
        index_expr = self._find_child(node, "Expression")
        arr_type = self._check_expression(arr_node)
        idx_type = self._check_expression(index_expr) if index_expr else ERROR_TYPE

        tok = self._first_token(arr_node)
        line = tok.line if tok else 1
        col = tok.column if tok else 1

        if idx_type != "int" and idx_type != ERROR_TYPE:
            idx_tok = self._first_token(index_expr) if index_expr else tok
            i_line = idx_tok.line if idx_tok else line
            i_col = idx_tok.column if idx_tok else col
            self._error(
                f"Array index must be of type int at line {i_line}, column {i_col}, but found {idx_type}."
            )

        if arr_type == ERROR_TYPE:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        if not arr_type.endswith("[]"):
            self._error(
                f"Indexing applied to non-array type {arr_type} at line {line}, column {col}."
            )
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        elem_type = arr_type[:-2]
        node.data_type = elem_type
        return elem_type

    def _check_member_access(self, node: ParseNode) -> str:
        obj_node = node.children[0]
        member_leaf = None
        for child in node.children[1:]:
            if child.token is not None and child.token.type is TokenType.IDENTIFIER:
                member_leaf = child
                break

        obj_type = self._check_expression(obj_node)
        if obj_type == ERROR_TYPE or member_leaf is None or member_leaf.token is None:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        m_tok = member_leaf.token
        entry = self.symtab.lookup_in_class(obj_type, m_tok.lexeme)
        if entry is None:
            self._error(
                f"Undeclared member '{m_tok.lexeme}' on type {obj_type} at line {m_tok.line}, column {m_tok.column}."
            )
            node.data_type = ERROR_TYPE
            return ERROR_TYPE

        member_leaf.symbol = entry
        member_leaf.data_type = entry.data_type
        node.symbol = entry
        node.data_type = entry.data_type
        return entry.data_type

    def _check_method_call(self, node: ParseNode) -> str:
        arg_list = self._find_child(node, "ArgList")
        arg_exprs = [c for c in arg_list.children if c.label == "Expression"] if arg_list else []
        arg_types = [self._check_expression(a) for a in arg_exprs]

        # Case 1: Qualified method call: obj.method(args)
        has_dot = any(c.token is not None and c.token.type is TokenType.DOT for c in node.children)
        if has_dot:
            obj_node = node.children[0]
            method_leaf = None
            for child in node.children[1:]:
                if child.token is not None and child.token.type is TokenType.IDENTIFIER:
                    method_leaf = child
                    break
            obj_type = self._check_expression(obj_node)
            if obj_type == ERROR_TYPE or method_leaf is None or method_leaf.token is None:
                node.data_type = ERROR_TYPE
                return ERROR_TYPE

            m_tok = method_leaf.token
            entry = self.symtab.lookup_in_class(obj_type, m_tok.lexeme)
            if entry is None or entry.kind != "method":
                self._error(
                    f"Undeclared method '{m_tok.lexeme}' on class '{obj_type}' at line {m_tok.line}, column {m_tok.column}."
                )
                node.data_type = ERROR_TYPE
                return ERROR_TYPE
            return self._validate_call_arguments(node, method_leaf, entry, m_tok, arg_exprs, arg_types)

        # Case 2: Unqualified method call: method(args)
        callee = node.children[0]
        if callee.token is None:
            node.data_type = ERROR_TYPE
            return ERROR_TYPE
        m_tok = callee.token
        entry = self.symtab.lookup(m_tok.lexeme)
        if entry is None or entry.kind != "method":
            self._error(f"Undeclared method '{m_tok.lexeme}' at line {m_tok.line}, column {m_tok.column}.")
            callee.data_type = ERROR_TYPE
            node.data_type = ERROR_TYPE
            return ERROR_TYPE
        return self._validate_call_arguments(node, callee, entry, m_tok, arg_exprs, arg_types)

    def _validate_call_arguments(
        self,
        call_node: ParseNode,
        callee_leaf: ParseNode,
        method_entry: SymbolEntry,
        m_tok: Token,
        arg_exprs: list[ParseNode],
        arg_types: list[str],
    ) -> str:
        callee_leaf.symbol = method_entry
        callee_leaf.data_type = method_entry.return_type or "void"
        call_node.symbol = method_entry
        call_node.data_type = method_entry.return_type or "void"

        expected_params = method_entry.param_types
        if len(arg_types) != len(expected_params):
            self._error(
                f"Method '{m_tok.lexeme}' expects {len(expected_params)} argument(s), "
                f"but got {len(arg_types)} at line {m_tok.line}, column {m_tok.column}."
            )
            return call_node.data_type

        for idx, (expected, actual) in enumerate(zip(expected_params, arg_types), start=1):
            if not is_compatible(expected, actual):
                a_tok = self._first_token(arg_exprs[idx - 1]) or m_tok
                self._error(
                    f"Argument {idx} of method '{m_tok.lexeme}' at line {a_tok.line}, column {a_tok.column} "
                    f"expects {expected}, but found {actual}."
                )
        return call_node.data_type


def analyze(parse_tree: ParseNode) -> tuple[SymbolTable, ParseNode, list[str]]:
    """Convenience function to run Phase 3 semantic analysis on a Parse Tree."""
    return SemanticAnalyzer(parse_tree).analyze()
