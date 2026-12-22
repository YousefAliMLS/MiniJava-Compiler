"""Recursive Descent Parser with Panic-Mode Error Recovery for Mini Java.

Ownership:
- Top-level rules, declarations, statements, and error recovery: Member 2 (Mostafa)
- Expression hierarchy (parse_expression through parse_arg_list): Member 4 (Yosef)
"""
from __future__ import annotations

from compiler.lexer import Token, TokenType
from compiler.parse_tree import ParseNode

_PRIMITIVE_TYPES = frozenset({
    TokenType.INT,
    TokenType.FLOAT,
    TokenType.BOOLEAN_TYPE,
    TokenType.CHAR,
    TokenType.STRING_TYPE,
})

_MODIFIER_TOKENS = frozenset({
    TokenType.PUBLIC,
    TokenType.STATIC,
})

_SYNC_TOKENS = frozenset({
    TokenType.SEMICOLON,
    TokenType.RCUR,
    TokenType.LCUR,
    TokenType.CLASS,
    TokenType.PUBLIC,
    TokenType.STATIC,
    TokenType.VOID,
    TokenType.INT,
    TokenType.FLOAT,
    TokenType.BOOLEAN_TYPE,
    TokenType.CHAR,
    TokenType.STRING_TYPE,
    TokenType.IF,
    TokenType.WHILE,
    TokenType.FOR,
    TokenType.RETURN,
    TokenType.EOF,
})


class ParseAbort(Exception):
    """Internal control-flow signal raised on syntax error to trigger recovery."""


class Parser:
    """Hand-written LL(k) Recursive Descent Parser for Mini Java."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens if tokens else [Token(TokenType.EOF, "", 1, 1)]
        self.pos = 0
        self.errors: list[str] = []

    # ------------------------------------------------------------------
    # Token stream helpers & Panic-Mode Recovery (Member 2)
    # ------------------------------------------------------------------

    def _current(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _advance(self) -> Token:
        tok = self._current()
        if tok.type is not TokenType.EOF:
            self.pos += 1
        return tok

    def _check(self, *types: TokenType) -> bool:
        return self._current().type in types

    def _match(self, *types: TokenType) -> ParseNode | None:
        if self._check(*types):
            tok = self._advance()
            return ParseNode(label=tok.type.value, token=tok)
        return None

    def _error(self, expected: str, tok: Token | None = None) -> None:
        offending = tok if tok is not None else self._current()
        msg = (
            f"Syntax Error: Expected {expected} at line {offending.line}, "
            f"column {offending.column}, but found {offending.describe()}."
        )
        self.errors.append(msg)

    def _expect(self, tok_type: TokenType, expected_desc: str) -> ParseNode:
        if self._check(tok_type):
            tok = self._advance()
            return ParseNode(label=tok.type.value, token=tok)
        self._error(expected_desc)
        raise ParseAbort()

    def _synchronize(self, stop_at_rcur: bool = True) -> None:
        """Skips tokens until a synchronization point is reached."""
        while not self._check(TokenType.EOF):
            if self._check(TokenType.SEMICOLON):
                self._advance()
                return
            if self._check(TokenType.RCUR):
                if stop_at_rcur:
                    return
                self._advance()
                return
            if self._current().type in _SYNC_TOKENS:
                return
            self._advance()

    # ------------------------------------------------------------------
    # Top-level & Declaration Grammar Rules (Member 2)
    # ------------------------------------------------------------------

    def parse_program(self) -> ParseNode:
        """Program -> ClassDecl Program | ClassDecl"""
        node = ParseNode("Program")
        if self._check(TokenType.EOF):
            self._error("'class'")
            return node

        while not self._check(TokenType.EOF):
            if self._check(TokenType.CLASS):
                node.add_child(self.parse_class_decl())
            else:
                self._error("'class'")
                self._advance()
                self._synchronize(stop_at_rcur=False)
        return node

    def parse_class_decl(self) -> ParseNode:
        """ClassDecl -> CLASS IDENTIFIER LCUR MemberList RCUR"""
        node = ParseNode("ClassDecl")
        try:
            node.add_child(self._expect(TokenType.CLASS, "'class'"))
            node.add_child(self._expect(TokenType.IDENTIFIER, "class identifier"))
            node.add_child(self._expect(TokenType.LCUR, "'{'"))
        except ParseAbort:
            self._synchronize(stop_at_rcur=False)
            return node

        node.add_child(self.parse_member_list())

        if self._check(TokenType.RCUR):
            node.add_child(self._match(TokenType.RCUR))
        else:
            self._error("'}'")
        return node

    def parse_member_list(self) -> ParseNode:
        """MemberList -> Member MemberList | epsilon"""
        node = ParseNode("MemberList")
        while not self._check(TokenType.RCUR, TokenType.EOF):
            member = self.parse_member()
            if member is not None:
                node.add_child(member)
        return node

    def _is_method_ahead(self) -> bool:
        """Looks past modifiers, return type, and method name for '('."""
        idx = self.pos
        n = len(self.tokens)

        while idx < n and self.tokens[idx].type in _MODIFIER_TOKENS:
            idx += 1

        if idx >= n:
            return False

        if self.tokens[idx].type is TokenType.VOID:
            idx += 1
        elif (
            self.tokens[idx].type in _PRIMITIVE_TYPES
            or self.tokens[idx].type is TokenType.IDENTIFIER
        ):
            idx += 1
            if (
                idx + 1 < n
                and self.tokens[idx].type is TokenType.LSQU
                and self.tokens[idx + 1].type is TokenType.RSQU
            ):
                idx += 2
        else:
            return False

        if idx < n and self.tokens[idx].type in (TokenType.IDENTIFIER, TokenType.MAIN):
            idx += 1
        else:
            return False

        return idx < n and self.tokens[idx].type is TokenType.LPAR

    def parse_member(self) -> ParseNode | None:
        """Member -> FieldDecl | MethodDecl"""
        if not (
            self._check(*_MODIFIER_TOKENS)
            or self._check(TokenType.VOID, TokenType.IDENTIFIER)
            or self._check(*_PRIMITIVE_TYPES)
        ):
            self._error("member declaration ('public', 'static', 'void', or type)")
            self._advance()
            self._synchronize(stop_at_rcur=True)
            return None

        node = ParseNode("Member")
        if self._is_method_ahead():
            node.add_child(self.parse_method_decl())
        else:
            node.add_child(self.parse_field_decl())
        return node

    def parse_modifiers(self) -> ParseNode:
        """Modifiers -> ('public' | 'static')*"""
        node = ParseNode("Modifiers")
        while self._check(*_MODIFIER_TOKENS):
            node.add_child(self._match(*_MODIFIER_TOKENS))
        return node

    def parse_return_type(self) -> ParseNode:
        """ReturnType -> VOID | Type"""
        node = ParseNode("ReturnType")
        if self._check(TokenType.VOID):
            node.add_child(self._match(TokenType.VOID))
        else:
            node.add_child(self.parse_type())
        return node

    def parse_type(self) -> ParseNode:
        """Type -> (INT | FLOAT | BOOLEAN_TYPE | CHAR | STRING_TYPE | IDENTIFIER) (LSQU RSQU)?"""
        node = ParseNode("Type")
        if self._check(*_PRIMITIVE_TYPES) or self._check(TokenType.IDENTIFIER):
            node.add_child(self._match(*_PRIMITIVE_TYPES, TokenType.IDENTIFIER))
        else:
            self._error("type ('int', 'float', 'boolean', 'char', 'String', or class name)")
            raise ParseAbort()

        if self._check(TokenType.LSQU):
            node.add_child(self._expect(TokenType.LSQU, "'['"))
            node.add_child(self._expect(TokenType.RSQU, "']'"))

        return node

    def parse_field_decl(self) -> ParseNode:
        """FieldDecl -> Modifiers Type IDENTIFIER (ASSIGN Expression)? SEMICOLON"""
        node = ParseNode("FieldDecl")
        try:
            node.add_child(self.parse_modifiers())
            node.add_child(self.parse_type())
            node.add_child(self._expect(TokenType.IDENTIFIER, "field identifier"))
            if self._check(TokenType.ASSIGN):
                node.add_child(self._match(TokenType.ASSIGN))
                node.add_child(self.parse_expression())
            node.add_child(self._expect(TokenType.SEMICOLON, "';'"))
        except ParseAbort:
            self._synchronize(stop_at_rcur=True)
        return node

    def parse_method_decl(self) -> ParseNode:
        """MethodDecl -> Modifiers ReturnType MethodName LPAR ParamList RPAR Block"""
        node = ParseNode("MethodDecl")
        try:
            node.add_child(self.parse_modifiers())
            node.add_child(self.parse_return_type())

            name_node = ParseNode("MethodName")
            if self._check(TokenType.IDENTIFIER, TokenType.MAIN):
                name_node.add_child(self._match(TokenType.IDENTIFIER, TokenType.MAIN))
            else:
                self._error("method name")
                raise ParseAbort()
            node.add_child(name_node)

            node.add_child(self._expect(TokenType.LPAR, "'('"))
            node.add_child(self.parse_param_list())
            node.add_child(self._expect(TokenType.RPAR, "')'"))
            node.add_child(self.parse_block())
        except ParseAbort:
            self._synchronize(stop_at_rcur=True)
        return node

    def parse_param_list(self) -> ParseNode:
        """ParamList -> Type IDENTIFIER (COMMA Type IDENTIFIER)* | epsilon"""
        node = ParseNode("ParamList")
        if not (self._check(*_PRIMITIVE_TYPES) or self._check(TokenType.IDENTIFIER)):
            return node

        while True:
            param = ParseNode("Param")
            param.add_child(self.parse_type())
            param.add_child(self._expect(TokenType.IDENTIFIER, "parameter identifier"))
            node.add_child(param)

            if self._check(TokenType.COMMA):
                node.add_child(self._match(TokenType.COMMA))
            else:
                break
        return node

    def parse_block(self) -> ParseNode:
        """Block -> LCUR StmtList RCUR"""
        node = ParseNode("Block")
        try:
            node.add_child(self._expect(TokenType.LCUR, "'{'"))
        except ParseAbort:
            self._synchronize(stop_at_rcur=True)
            return node

        node.add_child(self.parse_stmt_list())

        if self._check(TokenType.RCUR):
            node.add_child(self._match(TokenType.RCUR))
        else:
            self._error("'}'")
        return node

    def parse_stmt_list(self) -> ParseNode:
        """StmtList -> Statement StmtList | epsilon"""
        node = ParseNode("StmtList")
        while not self._check(TokenType.RCUR, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt is not None:
                node.add_child(stmt)
        return node

    # ------------------------------------------------------------------
    # Statement Grammar Rules (Member 2)
    # ------------------------------------------------------------------

    def _is_var_decl_ahead(self) -> bool:
        """Determines whether the current position starts a local variable declaration."""
        if self._check(*_PRIMITIVE_TYPES):
            return True
        if self._check(TokenType.IDENTIFIER):
            if self._peek(1).type is TokenType.IDENTIFIER:
                return True
            if (
                self._peek(1).type is TokenType.LSQU
                and self._peek(2).type is TokenType.RSQU
                and self._peek(3).type is TokenType.IDENTIFIER
            ):
                return True
        return False

    def _is_assign_stmt_ahead(self) -> bool:
        """Determines whether the current position starts an assignment statement."""
        if not self._check(TokenType.IDENTIFIER):
            return False
        if self._peek(1).type is TokenType.ASSIGN:
            return True
        if self._peek(1).type is TokenType.LSQU:
            depth = 0
            idx = self.pos + 1
            while idx < len(self.tokens):
                tt = self.tokens[idx].type
                if tt is TokenType.LSQU:
                    depth += 1
                elif tt is TokenType.RSQU:
                    depth -= 1
                    if depth == 0:
                        return (
                            idx + 1 < len(self.tokens)
                            and self.tokens[idx + 1].type is TokenType.ASSIGN
                        )
                elif tt in (TokenType.SEMICOLON, TokenType.EOF):
                    return False
                idx += 1
        return False

    def parse_statement(self) -> ParseNode | None:
        """Statement -> Block | IfStmt | WhileStmt | ForStmt | ReturnStmt
                     | VarDecl ';' | AssignStmt ';' | ExprStmt ';'
        """
        node = ParseNode("Statement")
        try:
            if self._check(TokenType.LCUR):
                node.add_child(self.parse_block())
            elif self._check(TokenType.IF):
                node.add_child(self.parse_if_stmt())
            elif self._check(TokenType.WHILE):
                node.add_child(self.parse_while_stmt())
            elif self._check(TokenType.FOR):
                node.add_child(self.parse_for_stmt())
            elif self._check(TokenType.RETURN):
                node.add_child(self.parse_return_stmt())
                node.add_child(self._expect(TokenType.SEMICOLON, "';'"))
            elif self._is_var_decl_ahead():
                node.add_child(self.parse_var_decl())
                node.add_child(self._expect(TokenType.SEMICOLON, "';'"))
            elif self._is_assign_stmt_ahead():
                node.add_child(self.parse_assign_stmt())
                node.add_child(self._expect(TokenType.SEMICOLON, "';'"))
            elif self._check(TokenType.SEMICOLON):
                node.add_child(self._match(TokenType.SEMICOLON))
            elif self._check(
                TokenType.IDENTIFIER,
                TokenType.NUMBER,
                TokenType.STRING,
                TokenType.BOOLEAN,
                TokenType.LPAR,
                TokenType.MATHOP,
                TokenType.LOGOP,
            ):
                node.add_child(self.parse_expr_stmt())
                node.add_child(self._expect(TokenType.SEMICOLON, "';'"))
            else:
                self._error("statement")
                self._advance()
                self._synchronize(stop_at_rcur=True)
                return None
        except ParseAbort:
            self._synchronize(stop_at_rcur=True)
        return node

    def parse_var_decl(self) -> ParseNode:
        """VarDecl -> Type IDENTIFIER (ASSIGN Expression)?"""
        node = ParseNode("VarDecl")
        node.add_child(self.parse_type())
        node.add_child(self._expect(TokenType.IDENTIFIER, "variable identifier"))
        if self._check(TokenType.ASSIGN):
            node.add_child(self._match(TokenType.ASSIGN))
            node.add_child(self.parse_expression())
        return node

    def parse_assign_stmt(self) -> ParseNode:
        """AssignStmt -> IDENTIFIER (LSQU Expression RSQU)? ASSIGN Expression"""
        node = ParseNode("AssignStmt")
        node.add_child(self._expect(TokenType.IDENTIFIER, "identifier"))
        if self._check(TokenType.LSQU):
            node.add_child(self._match(TokenType.LSQU))
            node.add_child(self.parse_expression())
            node.add_child(self._expect(TokenType.RSQU, "']'"))
        node.add_child(self._expect(TokenType.ASSIGN, "'='"))
        node.add_child(self.parse_expression())
        return node

    def parse_expr_stmt(self) -> ParseNode:
        """ExprStmt -> Expression"""
        node = ParseNode("ExprStmt")
        node.add_child(self.parse_expression())
        return node

    def parse_if_stmt(self) -> ParseNode:
        """IfStmt -> IF LPAR Expression RPAR Statement (ELSE Statement)?"""
        node = ParseNode("IfStmt")
        node.add_child(self._expect(TokenType.IF, "'if'"))
        node.add_child(self._expect(TokenType.LPAR, "'('"))
        if self._check(TokenType.RPAR):
            self._error("boolean condition expression")
            raise ParseAbort()
        node.add_child(self.parse_expression())
        node.add_child(self._expect(TokenType.RPAR, "')'"))

        then_stmt = self.parse_statement()
        if then_stmt is not None:
            node.add_child(then_stmt)

        if self._check(TokenType.ELSE):
            node.add_child(self._match(TokenType.ELSE))
            else_stmt = self.parse_statement()
            if else_stmt is not None:
                node.add_child(else_stmt)
        return node

    def parse_while_stmt(self) -> ParseNode:
        """WhileStmt -> WHILE LPAR Expression RPAR Statement"""
        node = ParseNode("WhileStmt")
        node.add_child(self._expect(TokenType.WHILE, "'while'"))
        node.add_child(self._expect(TokenType.LPAR, "'('"))
        if self._check(TokenType.RPAR):
            self._error("boolean condition expression")
            raise ParseAbort()
        node.add_child(self.parse_expression())
        node.add_child(self._expect(TokenType.RPAR, "')'"))

        body = self.parse_statement()
        if body is not None:
            node.add_child(body)
        return node

    def parse_for_stmt(self) -> ParseNode:
        """ForStmt -> FOR LPAR ForInit SEMICOLON Expression SEMICOLON ForUpdate RPAR Statement"""
        node = ParseNode("ForStmt")
        node.add_child(self._expect(TokenType.FOR, "'for'"))
        node.add_child(self._expect(TokenType.LPAR, "'('"))

        node.add_child(self.parse_for_init())
        node.add_child(self._expect(TokenType.SEMICOLON, "';'"))

        if self._check(TokenType.SEMICOLON):
            self._error("loop condition expression")
            raise ParseAbort()
        node.add_child(self.parse_expression())
        node.add_child(self._expect(TokenType.SEMICOLON, "';'"))

        node.add_child(self.parse_for_update())
        node.add_child(self._expect(TokenType.RPAR, "')'"))

        body = self.parse_statement()
        if body is not None:
            node.add_child(body)
        return node

    def parse_for_init(self) -> ParseNode:
        """ForInit -> VarDecl | AssignStmt | epsilon"""
        node = ParseNode("ForInit")
        if self._check(TokenType.SEMICOLON):
            return node
        if self._is_var_decl_ahead():
            node.add_child(self.parse_var_decl())
        elif self._is_assign_stmt_ahead():
            node.add_child(self.parse_assign_stmt())
        else:
            self._error("variable declaration or assignment in 'for' initializer")
            raise ParseAbort()
        return node

    def parse_for_update(self) -> ParseNode:
        """ForUpdate -> AssignStmt | ExprStmt | epsilon"""
        node = ParseNode("ForUpdate")
        if self._check(TokenType.RPAR):
            return node
        if self._is_assign_stmt_ahead():
            node.add_child(self.parse_assign_stmt())
        else:
            node.add_child(self.parse_expr_stmt())
        return node

    def parse_return_stmt(self) -> ParseNode:
        """ReturnStmt -> RETURN Expression?"""
        node = ParseNode("ReturnStmt")
        node.add_child(self._expect(TokenType.RETURN, "'return'"))
        if not self._check(TokenType.SEMICOLON):
            node.add_child(self.parse_expression())
        return node

    # ==================================================================
    # MEMBER 4 SECTION: Expression Grammar Rules (Yosef Mohamed Yacoup)
    # ==================================================================
    # Precedence (lowest -> highest):
    #   ||  ->  &&  ->  == !=  ->  < <= > >=  ->  + -  ->  * / %
    #   ->  unary ! + -  ->  postfix [] () .  ->  primary
    # Left recursion is removed with while loops.

    def _check_op(self, tok_type: TokenType, *lexemes: str) -> bool:
        tok = self._current()
        return tok.type is tok_type and tok.lexeme in lexemes

    def _binary_level(self, label: str, operand, tok_type: TokenType, *ops: str) -> ParseNode:
        """Generic left-associative binary level: operand (op operand)*"""
        left = operand()
        while self._check_op(tok_type, *ops):
            node = ParseNode(label)
            node.add_child(left)
            node.add_child(self._advance_as_node())
            node.add_child(operand())
            left = node
        return left

    def parse_expression(self) -> ParseNode:
        """Expression -> LogicalOr"""
        node = ParseNode("Expression")
        node.add_child(self.parse_logical_or())
        return node

    def parse_logical_or(self) -> ParseNode:
        """LogicalOr -> LogicalAnd ('||' LogicalAnd)*"""
        return self._binary_level("LogicalOr", self.parse_logical_and, TokenType.LOGOP, "||")

    def parse_logical_and(self) -> ParseNode:
        """LogicalAnd -> Equality ('&&' Equality)*"""
        return self._binary_level("LogicalAnd", self.parse_equality, TokenType.LOGOP, "&&")

    def parse_equality(self) -> ParseNode:
        """Equality -> Relational (('==' | '!=') Relational)*"""
        return self._binary_level("Equality", self.parse_relational, TokenType.LOGOP, "==", "!=")

    def parse_relational(self) -> ParseNode:
        """Relational -> Additive (('<' | '<=' | '>' | '>=') Additive)*"""
        return self._binary_level(
            "Relational", self.parse_additive, TokenType.LOGOP, "<", "<=", ">", ">="
        )

    def parse_additive(self) -> ParseNode:
        """Additive -> Multiplicative (('+' | '-') Multiplicative)*"""
        return self._binary_level("Additive", self.parse_multiplicative, TokenType.MATHOP, "+", "-")

    def parse_multiplicative(self) -> ParseNode:
        """Multiplicative -> Unary (('*' | '/' | '%') Unary)*"""
        return self._binary_level(
            "Multiplicative", self.parse_unary, TokenType.MATHOP, "*", "/", "%"
        )

    def parse_unary(self) -> ParseNode:
        """Unary -> ('!' | '+' | '-') Unary | Postfix"""
        if self._check_op(TokenType.LOGOP, "!") or self._check_op(TokenType.MATHOP, "+", "-"):
            node = ParseNode("Unary")
            node.add_child(self._advance_as_node())
            node.add_child(self.parse_unary())
            return node
        return self.parse_postfix()

    def parse_postfix(self) -> ParseNode:
        """Postfix -> Primary ( '[' Expression ']' | '(' ArgList ')' | '.' IDENTIFIER )*"""
        node = self.parse_primary()
        while self._check(TokenType.LSQU, TokenType.LPAR, TokenType.DOT):
            post = ParseNode("Postfix")
            post.add_child(node)
            if self._check(TokenType.LSQU):
                post.add_child(self._advance_as_node())
                post.add_child(self.parse_expression())
                post.add_child(self._expect(TokenType.RSQU, "']'"))
            elif self._check(TokenType.LPAR):
                post.add_child(self._advance_as_node())
                post.add_child(self.parse_arg_list())
                post.add_child(self._expect(TokenType.RPAR, "')'"))
            else:
                post.add_child(self._advance_as_node())
                post.add_child(self._expect(TokenType.IDENTIFIER, "member identifier after '.'"))
            node = post
        return node

    def parse_primary(self) -> ParseNode:
        """Primary -> IDENTIFIER | NUMBER | STRING | BOOLEAN | '(' Expression ')'"""
        node = ParseNode("Primary")
        if self._check(
            TokenType.IDENTIFIER, TokenType.NUMBER, TokenType.STRING, TokenType.BOOLEAN
        ):
            node.add_child(self._advance_as_node())
            return node
        if self._check(TokenType.LPAR):
            node.add_child(self._advance_as_node())
            node.add_child(self.parse_expression())
            node.add_child(self._expect(TokenType.RPAR, "')'"))
            return node
        self._error("expression")
        raise ParseAbort()

    def parse_arg_list(self) -> ParseNode:
        """ArgList -> Expression (',' Expression)* | epsilon"""
        node = ParseNode("ArgList")
        if self._check(TokenType.RPAR):
            return node
        node.add_child(self.parse_expression())
        while self._check(TokenType.COMMA):
            node.add_child(self._advance_as_node())
            node.add_child(self.parse_expression())
        return node

    def _advance_as_node(self) -> ParseNode:
        tok = self._advance()
        return ParseNode(label=tok.type.value, token=tok)


def parse(tokens: list[Token]) -> tuple[ParseNode, list[str]]:
    """Parses a token stream into a (ParseNode, syntax_errors) tuple."""
    parser = Parser(tokens)
    tree = parser.parse_program()
    return tree, parser.errors