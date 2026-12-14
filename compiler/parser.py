"""Phase 2: Recursive Descent Syntax Analyzer (Parser) for Mini Java.

Input:  Token stream list[Token] produced by Phase 1 (compiler/lexer.py).
Processing: Parses tokens using Recursive Descent according to the Mini Java CFG,
            builds a Parse Tree, and uses panic-mode error recovery to report
            multiple syntax errors in a single pass.
Output: (parse_tree, errors)
        - parse_tree: root ParseNode ("Program")
        - errors: list of formatted syntax error strings
"""
from __future__ import annotations

from compiler.lexer import Token, TokenType
from compiler.parse_tree import ParseNode

PRIMITIVE_TYPES = {
    TokenType.INT,
    TokenType.FLOAT,
    TokenType.BOOLEAN_TYPE,
    TokenType.CHAR,
    TokenType.STRING_TYPE,
}

SYNC_TOKENS = {
    TokenType.SEMICOLON,
    TokenType.RCUR,
    TokenType.IF,
    TokenType.WHILE,
    TokenType.FOR,
    TokenType.RETURN,
    TokenType.CLASS,
    TokenType.PUBLIC,
    TokenType.STATIC,
    TokenType.VOID,
    TokenType.INT,
    TokenType.FLOAT,
    TokenType.BOOLEAN_TYPE,
    TokenType.CHAR,
    TokenType.STRING_TYPE,
    TokenType.EOF,
}


class Parser:
    """Hand-crafted Recursive Descent Parser for Mini Java."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0
        self.errors: list[str] = []

    def parse(self) -> tuple[ParseNode, list[str]]:
        tree = self.parse_program()
        return tree, self.errors

    # ------------------------------------------------------------------
    # Token navigation helpers
    # ------------------------------------------------------------------

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]  # EOF

    def _current(self) -> Token:
        return self._peek(0)

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type is not TokenType.EOF:
            self.pos += 1
        return tok

    def _check(self, tok_type: TokenType) -> bool:
        return self._current().type is tok_type

    def _match(self, *tok_types: TokenType) -> Token | None:
        if self._current().type in tok_types:
            return self._advance()
        return None

    def _expect(self, tok_type: TokenType, expected_desc: str) -> Token | None:
        tok = self._current()
        if tok.type is tok_type:
            return self._advance()
        self._error(f"Expected {expected_desc} at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
        return None

    def _error(self, message: str) -> None:
        self.errors.append(f"Syntax Error: {message}")

    def _synchronize(self, stop_at_member: bool = False) -> None:
        """Panic-mode recovery: skip tokens until a safe synchronization point."""
        while not self._check(TokenType.EOF):
            tok_type = self._current().type
            if tok_type is TokenType.SEMICOLON:
                self._advance()
                return
            if tok_type is TokenType.RCUR:
                return
            if stop_at_member and tok_type in (
                TokenType.PUBLIC, TokenType.STATIC, TokenType.VOID,
                TokenType.CLASS, TokenType.INT, TokenType.FLOAT,
                TokenType.BOOLEAN_TYPE, TokenType.CHAR, TokenType.STRING_TYPE,
            ):
                return
            if not stop_at_member and tok_type in SYNC_TOKENS:
                return
            self._advance()

    # ------------------------------------------------------------------
    # Top-level structure: Program, ClassDecl, MemberList, Member
    # ------------------------------------------------------------------

    def parse_program(self) -> ParseNode:
        node = ParseNode("Program")
        if self._check(TokenType.EOF):
            tok = self._current()
            self._error(f"Expected 'class' at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
            return node

        while not self._check(TokenType.EOF):
            if self._check(TokenType.CLASS):
                node.add(self.parse_class_decl())
            else:
                tok = self._current()
                self._error(f"Expected 'class' at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
                self._advance()
        return node

    def parse_class_decl(self) -> ParseNode:
        node = ParseNode("ClassDecl")
        tok_class = self._expect(TokenType.CLASS, "'class'")
        if tok_class:
            node.add_token(tok_class)

        tok_name = self._expect(TokenType.IDENTIFIER, "class identifier")
        if tok_name:
            node.add_token(tok_name)

        tok_lcur = self._expect(TokenType.LCUR, "'{'")
        if tok_lcur:
            node.add_token(tok_lcur)
        else:
            self._synchronize(stop_at_member=True)

        node.add(self.parse_member_list())

        tok_rcur = self._expect(TokenType.RCUR, "'}'")
        if tok_rcur:
            node.add_token(tok_rcur)
        return node

    def parse_member_list(self) -> ParseNode:
        node = ParseNode("MemberList")
        while not self._check(TokenType.RCUR) and not self._check(TokenType.EOF):
            before = self.pos
            member = self.parse_member()
            if member is not None:
                node.add(member)
            # Guarantee forward progress on unexpected tokens
            if self.pos == before:
                self._advance()
        return node

    def parse_member(self) -> ParseNode | None:
        modifiers = self.parse_modifiers()

        # Void return type is always a method declaration
        if self._check(TokenType.VOID):
            ret_type = ParseNode("ReturnType")
            ret_type.add_token(self._advance())
            return self._finish_method_decl(modifiers, ret_type)

        if not self._is_type_start():
            tok = self._current()
            self._error(
                f"Expected member declaration at line {tok.line}, column {tok.column}, but found {tok.describe()}."
            )
            self._advance()
            self._synchronize(stop_at_member=True)
            return None

        type_node = self.parse_type()

        # Member name can be IDENTIFIER or MAIN
        if self._check(TokenType.IDENTIFIER) or self._check(TokenType.MAIN):
            name_tok = self._advance()
        else:
            tok = self._current()
            self._error(
                f"Expected member name at line {tok.line}, column {tok.column}, but found {tok.describe()}."
            )
            self._synchronize(stop_at_member=True)
            return None

        # '(' after name distinguishes MethodDecl from FieldDecl
        if self._check(TokenType.LPAR):
            ret_type = ParseNode("ReturnType")
            ret_type.add(type_node)
            return self._finish_method_decl(modifiers, ret_type, name_tok)

        return self._finish_field_decl(modifiers, type_node, name_tok)

    def parse_modifiers(self) -> ParseNode:
        node = ParseNode("Modifiers")
        while self._check(TokenType.PUBLIC) or self._check(TokenType.STATIC):
            node.add_token(self._advance())
        return node

    def _finish_field_decl(self, modifiers: ParseNode, type_node: ParseNode, name_tok: Token) -> ParseNode:
        node = ParseNode("FieldDecl")
        node.add(modifiers)
        node.add(type_node)
        node.add_token(name_tok)

        if self._check(TokenType.ASSIGN):
            node.add_token(self._advance())
            node.add(self.parse_expression())

        tok_semi = self._expect(TokenType.SEMICOLON, "';'")
        if tok_semi:
            node.add_token(tok_semi)
        else:
            self._synchronize(stop_at_member=True)
        return node

    def _finish_method_decl(
        self,
        modifiers: ParseNode,
        ret_type: ParseNode,
        name_tok: Token | None = None,
    ) -> ParseNode:
        node = ParseNode("MethodDecl")
        node.add(modifiers)
        node.add(ret_type)

        method_name = ParseNode("MethodName")
        if name_tok is None:
            if self._check(TokenType.IDENTIFIER) or self._check(TokenType.MAIN):
                name_tok = self._advance()
            else:
                tok = self._current()
                self._error(
                    f"Expected method name at line {tok.line}, column {tok.column}, but found {tok.describe()}."
                )
        if name_tok is not None:
            method_name.add_token(name_tok)
        node.add(method_name)

        tok_lpar = self._expect(TokenType.LPAR, "'('")
        if tok_lpar:
            node.add_token(tok_lpar)

        node.add(self.parse_param_list())

        tok_rpar = self._expect(TokenType.RPAR, "')'")
        if tok_rpar:
            node.add_token(tok_rpar)

        if self._check(TokenType.LCUR):
            node.add(self.parse_block())
        else:
            tok = self._current()
            self._error(f"Expected '{{' at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
            self._synchronize(stop_at_member=True)
        return node

    def parse_param_list(self) -> ParseNode:
        node = ParseNode("ParamList")
        if self._check(TokenType.RPAR) or self._check(TokenType.EOF):
            return node

        node.add(self.parse_param())
        while self._check(TokenType.COMMA):
            node.add_token(self._advance())
            node.add(self.parse_param())
        return node

    def parse_param(self) -> ParseNode:
        node = ParseNode("Param")
        if self._is_type_start():
            node.add(self.parse_type())
        else:
            tok = self._current()
            self._error(
                f"Expected parameter type at line {tok.line}, column {tok.column}, but found {tok.describe()}."
            )
            return node

        tok_name = self._expect(TokenType.IDENTIFIER, "parameter name")
        if tok_name:
            node.add_token(tok_name)
        return node

    def _is_type_start(self) -> bool:
        return self._current().type in PRIMITIVE_TYPES or self._check(TokenType.IDENTIFIER)

    def parse_type(self) -> ParseNode:
        node = ParseNode("Type")
        if self._current().type in PRIMITIVE_TYPES or self._check(TokenType.IDENTIFIER):
            node.add_token(self._advance())
        else:
            tok = self._current()
            self._error(f"Expected type at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
            return node

        # Optional array brackets: e.g., int[], String[]
        if self._check(TokenType.LSQU) and self._peek(1).type is TokenType.RSQU:
            node.add_token(self._advance())
            node.add_token(self._advance())
        return node

    # ------------------------------------------------------------------
    # Blocks and Statements
    # ------------------------------------------------------------------

    def parse_block(self) -> ParseNode:
        node = ParseNode("Block")
        tok_lcur = self._expect(TokenType.LCUR, "'{'")
        if tok_lcur:
            node.add_token(tok_lcur)

        stmt_list = ParseNode("StmtList")
        while not self._check(TokenType.RCUR) and not self._check(TokenType.EOF):
            before = self.pos
            stmt = self.parse_statement()
            if stmt is not None:
                stmt_list.add(stmt)
            if self.pos == before:
                self._advance()
        node.add(stmt_list)

        tok_rcur = self._expect(TokenType.RCUR, "'}'")
        if tok_rcur:
            node.add_token(tok_rcur)
        return node

    def _looks_like_var_decl(self) -> bool:
        """Check whether current position starts a local variable declaration."""
        if self._current().type in PRIMITIVE_TYPES:
            return True
        if self._check(TokenType.IDENTIFIER):
            nxt = self._peek(1).type
            if nxt is TokenType.IDENTIFIER:
                return True
            if nxt is TokenType.LSQU and self._peek(2).type is TokenType.RSQU and self._peek(3).type is TokenType.IDENTIFIER:
                return True
        return False

    def _looks_like_assign(self) -> bool:
        """Check whether current position is IDENTIFIER = ... or IDENTIFIER[expr] = ..."""
        if not self._check(TokenType.IDENTIFIER):
            return False
        if self._peek(1).type is TokenType.ASSIGN:
            return True
        if self._peek(1).type is TokenType.LSQU:
            depth = 0
            offset = 1
            while self._peek(offset).type is not TokenType.EOF:
                t = self._peek(offset).type
                if t is TokenType.LSQU:
                    depth += 1
                elif t is TokenType.RSQU:
                    depth -= 1
                    if depth == 0:
                        return self._peek(offset + 1).type is TokenType.ASSIGN
                elif t in (TokenType.SEMICOLON, TokenType.RCUR):
                    return False
                offset += 1
        return False

    def parse_statement(self) -> ParseNode | None:
        if self._check(TokenType.IF):
            return self.parse_if_stmt()
        if self._check(TokenType.WHILE):
            return self.parse_while_stmt()
        if self._check(TokenType.FOR):
            return self.parse_for_stmt()
        if self._check(TokenType.LCUR):
            return self.parse_block()
        if self._check(TokenType.RETURN):
            stmt = self.parse_return_stmt()
            tok_semi = self._expect(TokenType.SEMICOLON, "';'")
            if tok_semi:
                stmt.add_token(tok_semi)
            else:
                self._synchronize()
            return stmt

        if self._looks_like_var_decl():
            stmt = self.parse_var_decl()
            tok_semi = self._expect(TokenType.SEMICOLON, "';'")
            if tok_semi:
                stmt.add_token(tok_semi)
            else:
                self._synchronize()
            return stmt

        if self._looks_like_assign():
            stmt = self.parse_assign_stmt()
            tok_semi = self._expect(TokenType.SEMICOLON, "';'")
            if tok_semi:
                stmt.add_token(tok_semi)
            else:
                self._synchronize()
            return stmt

        # Expression statement (e.g., method call)
        if self._is_expression_start():
            stmt = self.parse_expr_stmt()
            tok_semi = self._expect(TokenType.SEMICOLON, "';'")
            if tok_semi:
                stmt.add_token(tok_semi)
            else:
                self._synchronize()
            return stmt

        tok = self._current()
        self._error(f"Unexpected token {tok.describe()} at line {tok.line}, column {tok.column}.")
        self._advance()
        self._synchronize()
        return None

    def parse_var_decl(self) -> ParseNode:
        node = ParseNode("VarDecl")
        node.add(self.parse_type())
        tok_name = self._expect(TokenType.IDENTIFIER, "variable name")
        if tok_name:
            node.add_token(tok_name)
        if self._check(TokenType.ASSIGN):
            node.add_token(self._advance())
            node.add(self.parse_expression())
        return node

    def parse_assign_stmt(self) -> ParseNode:
        node = ParseNode("AssignStmt")
        target = ParseNode("Target")
        tok_name = self._expect(TokenType.IDENTIFIER, "identifier")
        if tok_name:
            target.add_token(tok_name)
        if self._check(TokenType.LSQU):
            target.add_token(self._advance())
            target.add(self.parse_expression())
            tok_rsqu = self._expect(TokenType.RSQU, "']'")
            if tok_rsqu:
                target.add_token(tok_rsqu)
        node.add(target)

        tok_assign = self._expect(TokenType.ASSIGN, "'='")
        if tok_assign:
            node.add_token(tok_assign)
        node.add(self.parse_expression())
        return node

    def parse_expr_stmt(self) -> ParseNode:
        node = ParseNode("ExprStmt")
        node.add(self.parse_expression())
        return node

    def parse_return_stmt(self) -> ParseNode:
        node = ParseNode("ReturnStmt")
        node.add_token(self._advance())  # 'return'
        if not self._check(TokenType.SEMICOLON) and not self._check(TokenType.RCUR) and not self._check(TokenType.EOF):
            node.add(self.parse_expression())
        return node

    def parse_if_stmt(self) -> ParseNode:
        node = ParseNode("IfStmt")
        node.add_token(self._advance())  # 'if'
        tok_lpar = self._expect(TokenType.LPAR, "'('")
        if tok_lpar:
            node.add_token(tok_lpar)

        if self._check(TokenType.RPAR):
            tok = self._current()
            self._error(f"Expected condition expression at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
        else:
            node.add(self.parse_expression())

        tok_rpar = self._expect(TokenType.RPAR, "')'")
        if tok_rpar:
            node.add_token(tok_rpar)

        node.add(self.parse_statement())

        # Dangling-else: binds to the nearest unmatched if
        if self._check(TokenType.ELSE):
            node.add_token(self._advance())
            node.add(self.parse_statement())
        return node

    def parse_while_stmt(self) -> ParseNode:
        node = ParseNode("WhileStmt")
        node.add_token(self._advance())  # 'while'
        tok_lpar = self._expect(TokenType.LPAR, "'('")
        if tok_lpar:
            node.add_token(tok_lpar)

        if self._check(TokenType.RPAR):
            tok = self._current()
            self._error(f"Expected condition expression at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
        else:
            node.add(self.parse_expression())

        tok_rpar = self._expect(TokenType.RPAR, "')'")
        if tok_rpar:
            node.add_token(tok_rpar)

        node.add(self.parse_statement())
        return node

    def parse_for_stmt(self) -> ParseNode:
        node = ParseNode("ForStmt")
        node.add_token(self._advance())  # 'for'
        tok_lpar = self._expect(TokenType.LPAR, "'('")
        if tok_lpar:
            node.add_token(tok_lpar)

        # ForInit
        for_init = ParseNode("ForInit")
        if not self._check(TokenType.SEMICOLON):
            if self._looks_like_var_decl():
                for_init.add(self.parse_var_decl())
            elif self._looks_like_assign():
                for_init.add(self.parse_assign_stmt())
            else:
                for_init.add(self.parse_expression())
        node.add(for_init)

        tok_s1 = self._expect(TokenType.SEMICOLON, "';'")
        if tok_s1:
            node.add_token(tok_s1)

        # Condition Expression
        if not self._check(TokenType.SEMICOLON):
            node.add(self.parse_expression())

        tok_s2 = self._expect(TokenType.SEMICOLON, "';'")
        if tok_s2:
            node.add_token(tok_s2)

        # ForUpdate
        for_update = ParseNode("ForUpdate")
        if not self._check(TokenType.RPAR):
            if self._looks_like_assign():
                for_update.add(self.parse_assign_stmt())
            else:
                for_update.add(self.parse_expression())
        node.add(for_update)

        tok_rpar = self._expect(TokenType.RPAR, "')'")
        if tok_rpar:
            node.add_token(tok_rpar)

        node.add(self.parse_statement())
        return node

    # ------------------------------------------------------------------
    # Expressions (Precedence from lowest to highest, left-associative)
    # ------------------------------------------------------------------

    def _is_expression_start(self) -> bool:
        tok = self._current()
        if tok.type in (TokenType.NUMBER, TokenType.STRING, TokenType.BOOLEAN, TokenType.IDENTIFIER, TokenType.LPAR):
            return True
        if tok.type in (TokenType.MATHOP, TokenType.LOGOP) and tok.lexeme in ("!", "-", "+"):
            return True
        return False

    def parse_expression(self) -> ParseNode:
        node = ParseNode("Expression")
        node.add(self.parse_logical_or())
        return node

    def parse_logical_or(self) -> ParseNode:
        left = self.parse_logical_and()
        while self._check(TokenType.LOGOP) and self._current().lexeme == "||":
            op = self._advance()
            right = self.parse_logical_and()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_logical_and(self) -> ParseNode:
        left = self.parse_equality()
        while self._check(TokenType.LOGOP) and self._current().lexeme == "&&":
            op = self._advance()
            right = self.parse_equality()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_equality(self) -> ParseNode:
        left = self.parse_relational()
        while self._check(TokenType.LOGOP) and self._current().lexeme in ("==", "!="):
            op = self._advance()
            right = self.parse_relational()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_relational(self) -> ParseNode:
        left = self.parse_additive()
        while self._check(TokenType.LOGOP) and self._current().lexeme in ("<", "<=", ">", ">="):
            op = self._advance()
            right = self.parse_additive()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_additive(self) -> ParseNode:
        left = self.parse_multiplicative()
        while self._check(TokenType.MATHOP) and self._current().lexeme in ("+", "-"):
            op = self._advance()
            right = self.parse_multiplicative()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_multiplicative(self) -> ParseNode:
        left = self.parse_unary()
        while self._check(TokenType.MATHOP) and self._current().lexeme in ("*", "/", "%"):
            op = self._advance()
            right = self.parse_unary()
            parent = ParseNode("BinaryExpr")
            parent.add(left)
            parent.add_token(op)
            parent.add(right)
            left = parent
        return left

    def parse_unary(self) -> ParseNode:
        tok = self._current()
        if (tok.type is TokenType.LOGOP and tok.lexeme == "!") or (
            tok.type is TokenType.MATHOP and tok.lexeme in ("-", "+")
        ):
            op = self._advance()
            operand = self.parse_unary()
            node = ParseNode("UnaryExpr")
            node.add_token(op)
            node.add(operand)
            return node
        return self.parse_postfix()

    def parse_postfix(self) -> ParseNode:
        node = self.parse_primary()
        while True:
            if self._check(TokenType.LSQU):
                # Array indexing: expr[index]
                access = ParseNode("ArrayAccess")
                access.add(node)
                access.add_token(self._advance())  # '['
                access.add(self.parse_expression())
                tok_rsqu = self._expect(TokenType.RSQU, "']'")
                if tok_rsqu:
                    access.add_token(tok_rsqu)
                node = access
            elif self._check(TokenType.LPAR):
                # Direct method call: foo(args)
                call = ParseNode("MethodCall")
                call.add(node)
                call.add_token(self._advance())  # '('
                call.add(self.parse_arg_list())
                tok_rpar = self._expect(TokenType.RPAR, "')'")
                if tok_rpar:
                    call.add_token(tok_rpar)
                node = call
            elif self._check(TokenType.DOT):
                # Member access or method call: obj.member or obj.method(args)
                dot_tok = self._advance()
                member_tok = self._expect(TokenType.IDENTIFIER, "member identifier")
                if self._check(TokenType.LPAR):
                    call = ParseNode("MethodCall")
                    call.add(node)
                    call.add_token(dot_tok)
                    if member_tok:
                        call.add_token(member_tok)
                    call.add_token(self._advance())  # '('
                    call.add(self.parse_arg_list())
                    tok_rpar = self._expect(TokenType.RPAR, "')'")
                    if tok_rpar:
                        call.add_token(tok_rpar)
                    node = call
                else:
                    access = ParseNode("MemberAccess")
                    access.add(node)
                    access.add_token(dot_tok)
                    if member_tok:
                        access.add_token(member_tok)
                    node = access
            else:
                break
        return node

    def parse_primary(self) -> ParseNode:
        tok = self._current()
        if tok.type in (TokenType.NUMBER, TokenType.STRING, TokenType.BOOLEAN, TokenType.IDENTIFIER):
            self._advance()
            return ParseNode(label=tok.type.value, token=tok)

        if tok.type is TokenType.LPAR:
            node = ParseNode("ParenExpr")
            node.add_token(self._advance())  # '('
            node.add(self.parse_expression())
            tok_rpar = self._expect(TokenType.RPAR, "')'")
            if tok_rpar:
                node.add_token(tok_rpar)
            return node

        self._error(f"Expected expression at line {tok.line}, column {tok.column}, but found {tok.describe()}.")
        return ParseNode("ErrorExpr")

    def parse_arg_list(self) -> ParseNode:
        node = ParseNode("ArgList")
        if self._check(TokenType.RPAR) or self._check(TokenType.EOF):
            return node
        node.add(self.parse_expression())
        while self._check(TokenType.COMMA):
            node.add_token(self._advance())
            node.add(self.parse_expression())
        return node


def parse(tokens: list[Token]) -> tuple[ParseNode, list[str]]:
    """Convenience function to parse a list of tokens."""
    return Parser(tokens).parse()
