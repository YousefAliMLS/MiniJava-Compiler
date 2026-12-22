"""Unit tests for the Phase 1 lexer (compiler/lexer.py)."""
from __future__ import annotations

import unittest

from compiler.lexer import TokenType, tokenize


class TestLexer(unittest.TestCase):
    def test_basic_program_tokens_and_eof(self) -> None:
        source = """class Test {
    public static void main(String[] args) {
        int x = 10;
    }
}"""
        tokens, errors = tokenize(source)

        self.assertEqual(errors, [])
        self.assertGreater(len(tokens), 1)
        self.assertEqual(tokens[0].type, TokenType.CLASS)
        # The identifier must match the source (not a hard-coded unrelated name).
        self.assertEqual(tokens[1].lexeme, "Test")
        self.assertEqual(tokens[-1].type, TokenType.EOF)

        lexemes = [token.lexeme for token in tokens]
        for expected in ("main", "int", "x", "10", ";", "{", "}"):
            self.assertIn(expected, lexemes)

    def test_comments_are_ignored_and_identifiers_are_case_sensitive(self) -> None:
        source = """// single line comment
        /* multi
           line comment */
        class Class { int className = 1; }"""
        tokens, errors = tokenize(source)

        self.assertEqual(errors, [])
        self.assertEqual(tokens[0].type, TokenType.CLASS)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[1].lexeme, "Class")
        self.assertIn("className", [token.lexeme for token in tokens])

    def test_operators_use_maximal_munch(self) -> None:
        source = "== != <= >= && || ! = + - * / % < >"
        tokens, errors = tokenize(source)

        self.assertEqual(errors, [])
        lexemes = [token.lexeme for token in tokens if token.type != TokenType.EOF]
        self.assertEqual(
            lexemes,
            ["==", "!=", "<=", ">=", "&&", "||", "!", "=", "+", "-", "*", "/", "%", "<", ">"],
        )

    def test_numeric_string_char_and_boolean_literals(self) -> None:
        source = '42 3.14 "hello" \'A\' true false'
        tokens, errors = tokenize(source)

        self.assertEqual(errors, [])
        lexemes = [token.lexeme for token in tokens if token.type != TokenType.EOF]
        self.assertEqual(lexemes, ["42", "3.14", '"hello"', "'A'", "true", "false"])
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_invalid_character_is_reported_and_scanning_continues(self) -> None:
        tokens, errors = tokenize("int x = 10 @ 5; int y = 2;")

        self.assertEqual(len(errors), 1)
        self.assertIn("invalid character '@'", errors[0])
        lexemes = [token.lexeme for token in tokens]
        self.assertIn("y", lexemes)
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_invalid_identifier_is_reported(self) -> None:
        _, errors = tokenize("1name = 5;")
        self.assertEqual(len(errors), 1)
        self.assertIn("invalid identifier '1name'", errors[0])

    def test_unclosed_string_literal_is_reported(self) -> None:
        _, errors = tokenize('String name = "Ali;')
        self.assertEqual(len(errors), 1)
        self.assertIn("unclosed string literal", errors[0])

    def test_unclosed_comment_is_reported(self) -> None:
        _, errors = tokenize("/* unclosed comment")
        self.assertEqual(len(errors), 1)
        self.assertIn("unclosed comment", errors[0])


if __name__ == "__main__":
    unittest.main()
