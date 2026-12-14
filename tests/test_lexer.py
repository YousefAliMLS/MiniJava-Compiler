"""Unit tests for the simplified Phase 1 Lexer (compiler/lexer.py)."""
from __future__ import annotations

import unittest

from compiler.lexer import TokenType, tokenize


class TestLexer(unittest.TestCase):
    def test_pdf_sample_tokens(self) -> None:
        source = """class Student {
    public static void main() {
        int age = 20;
        float grade = 85.5;
        String name = "Ali";
        if (grade >= 50) {
            grade = grade + 5;
        }
    }
}"""
        tokens, errors = tokenize(source)
        self.assertEqual(errors, [])
        # 41 tokens + 1 EOF = 42
        self.assertEqual(len(tokens), 42)
        self.assertEqual(tokens[0].type, TokenType.CLASS)
        self.assertEqual(tokens[1].lexeme, "Student")
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_comments_and_case_sensitivity(self) -> None:
        source = """// single line comment
        /* multi
           line comment */
        class Class { int x = 1; }"""
        tokens, errors = tokenize(source)
        self.assertEqual(errors, [])
        self.assertEqual(tokens[0].type, TokenType.CLASS)
        self.assertEqual(tokens[1].type, TokenType.IDENTIFIER)
        self.assertEqual(tokens[1].lexeme, "Class")

    def test_operators_maximal_munch(self) -> None:
        tokens, errors = tokenize("== != <= >= && || ! = + - * / % < >")
        self.assertEqual(errors, [])
        lexemes = [t.lexeme for t in tokens[:-1]]
        self.assertEqual(
            lexemes,
            ["==", "!=", "<=", ">=", "&&", "||", "!", "=", "+", "-", "*", "/", "%", "<", ">"],
        )

    def test_all_four_lexical_errors(self) -> None:
        _, err1 = tokenize("int x = 10 @ 5;")
        self.assertEqual(len(err1), 1)
        self.assertIn("invalid character '@'", err1[0])

        _, err2 = tokenize("1name = 5;")
        self.assertEqual(len(err2), 1)
        self.assertIn("invalid identifier '1name'", err2[0])

        _, err3 = tokenize('String name = "Ali;')
        self.assertEqual(len(err3), 1)
        self.assertIn("unclosed string literal", err3[0])

        _, err4 = tokenize("/* unclosed comment")
        self.assertEqual(len(err4), 1)
        self.assertIn("unclosed comment", err4[0])


if __name__ == "__main__":
    unittest.main()
