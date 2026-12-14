"""Phase 1: Simplified Lexical Analyzer (Scanner) for Mini Java.

Input:  Raw Mini Java source code string.
Processing: Character-by-character scanning (no regex or external libraries)
            that skips whitespace/comments, classifies keywords, identifiers,
            literals, operators, and delimiters, and collects lexical errors.
Output: (tokens, errors)
        - tokens: list of Token(type, lexeme, line, column) ending with EOF
        - errors: list of formatted lexical error strings
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TokenType(Enum):
    # Keywords
    CLASS = "CLASS"
    PUBLIC = "PUBLIC"
    STATIC = "STATIC"
    VOID = "VOID"
    INT = "INT"
    FLOAT = "FLOAT"
    BOOLEAN_TYPE = "BOOLEAN_TYPE"
    CHAR = "CHAR"
    STRING_TYPE = "STRING_TYPE"
    IF = "IF"
    ELSE = "ELSE"
    WHILE = "WHILE"
    FOR = "FOR"
    RETURN = "RETURN"
    MAIN = "MAIN"

    # Identifiers and literals
    IDENTIFIER = "IDENTIFIER"
    NUMBER = "NUMBER"
    STRING = "STRING"
    BOOLEAN = "BOOLEAN"

    # Operators
    MATHOP = "MATHOP"
    LOGOP = "LOGOP"
    ASSIGN = "ASSIGN"

    # Delimiters
    LPAR = "LPAR"
    RPAR = "RPAR"
    LCUR = "LCUR"
    RCUR = "RCUR"
    LSQU = "LSQU"
    RSQU = "RSQU"
    SEMICOLON = "SEMICOLON"
    COMMA = "COMMA"
    DOT = "DOT"

    EOF = "EOF"


KEYWORDS: dict[str, TokenType] = {
    "class": TokenType.CLASS,
    "public": TokenType.PUBLIC,
    "static": TokenType.STATIC,
    "void": TokenType.VOID,
    "int": TokenType.INT,
    "float": TokenType.FLOAT,
    "boolean": TokenType.BOOLEAN_TYPE,
    "char": TokenType.CHAR,
    "String": TokenType.STRING_TYPE,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "return": TokenType.RETURN,
    "main": TokenType.MAIN,
    "true": TokenType.BOOLEAN,
    "false": TokenType.BOOLEAN,
}

DELIMITERS: dict[str, TokenType] = {
    "(": TokenType.LPAR,
    ")": TokenType.RPAR,
    "{": TokenType.LCUR,
    "}": TokenType.RCUR,
    "[": TokenType.LSQU,
    "]": TokenType.RSQU,
    ";": TokenType.SEMICOLON,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
}

MATH_OPERATORS = {"+", "-", "*", "/", "%"}
TWO_CHAR_LOGOPS = {"==", "!=", "<=", ">=", "&&", "||"}
SINGLE_LOGOPS = {"<", ">", "!"}


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int

    def format(self) -> str:
        return f"Lexeme: {self.lexeme}, Token: {self.type.value}"

    def describe(self) -> str:
        if self.type is TokenType.EOF:
            return "end of input"
        return f"'{self.lexeme}'"


def _is_letter(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def _is_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


def _is_ident_part(ch: str) -> bool:
    return _is_letter(ch) or _is_digit(ch) or ch == "_"


class Lexer:
    """Hand-crafted character-by-character scanner for Mini Java."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []
        self.errors: list[str] = []

    def tokenize(self) -> tuple[list[Token], list[str]]:
        while self.pos < len(self.source):
            self._skip_whitespace_and_comments()
            if self.pos >= len(self.source):
                break

            ch = self._peek()
            start_line = self.line
            start_col = self.column

            if ch in DELIMITERS:
                self.tokens.append(Token(DELIMITERS[ch], ch, start_line, start_col))
                self._advance()
            elif _is_letter(ch) or ch == "_":
                self._scan_identifier_or_keyword()
            elif _is_digit(ch):
                self._scan_number_or_invalid_ident()
            elif ch in ('"', "'"):
                self._scan_string()
            elif ch in ("=", "+", "-", "*", "/", "%", "<", ">", "!", "&", "|"):
                self._scan_operator()
            else:
                self.errors.append(
                    f"Lexical Error: invalid character '{ch}' at line {start_line}, column {start_col}."
                )
                self._advance()

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return self.tokens, self.errors

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return ""

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _skip_whitespace_and_comments(self) -> None:
        while self.pos < len(self.source):
            ch = self._peek()
            if ch in (" ", "\t", "\n", "\r", "\f", "\v"):
                self._advance()
            elif ch == "/" and self._peek(1) == "/":
                self._advance()
                self._advance()
                while self.pos < len(self.source) and self._peek() != "\n":
                    self._advance()
            elif ch == "/" and self._peek(1) == "*":
                start_line, start_col = self.line, self.column
                self._advance()
                self._advance()
                closed = False
                while self.pos < len(self.source):
                    if self._peek() == "*" and self._peek(1) == "/":
                        self._advance()
                        self._advance()
                        closed = True
                        break
                    self._advance()
                if not closed:
                    self.errors.append(
                        f"Lexical Error: unclosed comment starting at line {start_line}, column {start_col}."
                    )
                    break
            else:
                break

    def _scan_identifier_or_keyword(self) -> None:
        start_pos = self.pos
        start_line, start_col = self.line, self.column
        self._advance()
        while self.pos < len(self.source) and _is_ident_part(self._peek()):
            self._advance()
        lexeme = self.source[start_pos:self.pos]
        tok_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
        self.tokens.append(Token(tok_type, lexeme, start_line, start_col))

    def _scan_number_or_invalid_ident(self) -> None:
        start_pos = self.pos
        start_line, start_col = self.line, self.column

        while self.pos < len(self.source) and _is_digit(self._peek()):
            self._advance()

        # Decimal point belongs to float only when followed by a digit
        if self._peek() == "." and _is_digit(self._peek(1)):
            self._advance()
            while self.pos < len(self.source) and _is_digit(self._peek()):
                self._advance()

        # Digit-prefixed identifier like 1name or 12.3abc is a lexical error
        if self.pos < len(self.source) and (_is_letter(self._peek()) or self._peek() == "_"):
            while self.pos < len(self.source) and _is_ident_part(self._peek()):
                self._advance()
            bad = self.source[start_pos:self.pos]
            self.errors.append(
                f"Lexical Error: invalid identifier '{bad}' at line {start_line}, column {start_col}."
            )
            return

        lexeme = self.source[start_pos:self.pos]
        self.tokens.append(Token(TokenType.NUMBER, lexeme, start_line, start_col))

    def _scan_string(self) -> None:
        start_pos = self.pos
        start_line, start_col = self.line, self.column
        quote = self._advance()

        while self.pos < len(self.source):
            ch = self._peek()
            if ch == "\n":
                break
            if ch == "\\":
                self._advance()
                if self.pos >= len(self.source) or self._peek() == "\n":
                    break
                self._advance()
                continue
            if ch == quote:
                self._advance()
                lexeme = self.source[start_pos:self.pos]
                self.tokens.append(Token(TokenType.STRING, lexeme, start_line, start_col))
                return
            self._advance()

        self.errors.append(
            f"Lexical Error: unclosed string literal starting at line {start_line}, column {start_col}."
        )

    def _scan_operator(self) -> None:
        start_line, start_col = self.line, self.column
        two = self.source[self.pos:self.pos + 2]
        if two in TWO_CHAR_LOGOPS:
            self._advance()
            self._advance()
            self.tokens.append(Token(TokenType.LOGOP, two, start_line, start_col))
            return

        ch = self._peek()
        if ch == "=":
            self._advance()
            self.tokens.append(Token(TokenType.ASSIGN, ch, start_line, start_col))
        elif ch in MATH_OPERATORS:
            self._advance()
            self.tokens.append(Token(TokenType.MATHOP, ch, start_line, start_col))
        elif ch in SINGLE_LOGOPS:
            self._advance()
            self.tokens.append(Token(TokenType.LOGOP, ch, start_line, start_col))
        else:
            # Lone '&' or '|' is not a valid Mini Java operator
            self.errors.append(
                f"Lexical Error: invalid character '{ch}' at line {start_line}, column {start_col}."
            )
            self._advance()


def tokenize(source: str) -> tuple[list[Token], list[str]]:
    """Convenience function to tokenize a Mini Java source string."""
    return Lexer(source).tokenize()
