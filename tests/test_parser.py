"""Unit tests for Phase 2 Syntax Analyzer (compiler/parser.py & parse_tree.py)."""
from __future__ import annotations

import unittest

from compiler.lexer import tokenize
from compiler.parse_tree import format_tree
from compiler.parser import parse


class TestParser(unittest.TestCase):
    def _parse_source(self, source: str):
        tokens, lex_errors = tokenize(source)
        tree, syntax_errors = parse(tokens)
        return tree, lex_errors, syntax_errors

    def test_pdf_sample_valid(self) -> None:
        source = """class Student {
    public static void main() {
        int age = 20;
        if (age >= 18) {
            age = age + 1;
        }
    }
}"""
        tree, lex_errors, syntax_errors = self._parse_source(source)
        self.assertEqual(lex_errors, [])
        self.assertEqual(syntax_errors, [])
        rendered = format_tree(tree)
        self.assertIn("Program", rendered)
        self.assertIn("ClassDecl", rendered)
        self.assertIn("MethodDecl", rendered)
        self.assertIn("IfStmt", rendered)

    def test_fields_methods_loops_and_expressions(self) -> None:
        source = """class Calculator {
    public int base = 10;
    public int compute(int x, float y) {
        int sum = 0;
        for (int i = 0; i < x; i = i + 1) {
            sum = sum + i * 2;
        }
        while (sum > 0 && !(x == 0)) {
            sum = sum - 1;
        }
        return sum;
    }
    public static void main(String[] args) {
        int[] nums;
        int v = nums[0];
        compute(5, 2.5);
    }
}"""
        tree, lex_errors, syntax_errors = self._parse_source(source)
        self.assertEqual(lex_errors, [])
        self.assertEqual(syntax_errors, [])
        rendered = format_tree(tree)
        self.assertIn("FieldDecl", rendered)
        self.assertIn("ForStmt", rendered)
        self.assertIn("WhileStmt", rendered)
        self.assertIn("ArrayAccess", rendered)
        self.assertIn("MethodCall", rendered)

    def test_dangling_else_binds_to_inner_if(self) -> None:
        source = """class Test {
    public static void main() {
        if (true)
            if (false)
                int a = 1;
            else
                int b = 2;
    }
}"""
        tree, lex_errors, syntax_errors = self._parse_source(source)
        self.assertEqual(lex_errors, [])
        self.assertEqual(syntax_errors, [])
        # Outer IfStmt should NOT have an ELSE child; inner IfStmt SHOULD have ELSE.
        cls = tree.children[0]
        method = cls.children[3].children[0]
        block = method.children[-1]
        outer_if = block.children[1].children[0]
        outer_has_else = any(c.token and c.token.lexeme == "else" for c in outer_if.children)
        inner_if = [c for c in outer_if.children if c.label == "IfStmt"][0]
        inner_has_else = any(c.token and c.token.lexeme == "else" for c in inner_if.children)
        self.assertFalse(outer_has_else)
        self.assertTrue(inner_has_else)

    def test_operator_precedence(self) -> None:
        source = """class Prec {
    public static void main() {
        int x = 1 + 2 * 3;
    }
}"""
        tree, _, syntax_errors = self._parse_source(source)
        self.assertEqual(syntax_errors, [])
        # Top binary op should be '+', with right child '*'
        rendered = format_tree(tree)
        plus_idx = rendered.index("MATHOP: +")
        star_idx = rendered.index("MATHOP: *")
        self.assertLess(plus_idx, star_idx)

    def test_missing_semicolon_and_panic_mode_recovery(self) -> None:
        source = """class Broken {
    public static void main() {
        int age = 20
        int grade = 50
        if () {
            age = 1;
        }
    }
}"""
        _, lex_errors, syntax_errors = self._parse_source(source)
        self.assertEqual(lex_errors, [])
        # Should report multiple syntax errors in a single run
        self.assertGreaterEqual(len(syntax_errors), 3)
        self.assertTrue(any("Expected ';'" in e for e in syntax_errors))
        self.assertTrue(any("Expected condition expression" in e for e in syntax_errors))

    def test_lexical_error_does_not_crash_parser(self) -> None:
        source = """class LexErr {
    public static void main() {
        int x = 10 @ 5;
    }
}"""
        tree, lex_errors, _ = self._parse_source(source)
        self.assertEqual(len(lex_errors), 1)
        self.assertEqual(tree.label, "Program")


if __name__ == "__main__":
    unittest.main()
