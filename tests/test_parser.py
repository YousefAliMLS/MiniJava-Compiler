"""Unit tests for the Phase 2 Parser (compiler/parser.py) - expressions and statements."""
from __future__ import annotations

import unittest

from compiler.lexer import tokenize
from compiler.parse_tree import ParseNode
from compiler.parser import parse


def parse_src(source: str):
    tokens, lex_errors = tokenize(source)
    assert lex_errors == [], lex_errors
    return parse(tokens)


def wrap(stmts: str) -> str:
    return "class T { public static void main() { " + stmts + " } }"


def find_all(node: ParseNode, label: str) -> list[ParseNode]:
    found = [node] if node.label == label else []
    for child in node.children:
        found.extend(find_all(child, label))
    return found


def first_expr(source_stmt: str) -> ParseNode:
    tree, errors = parse_src(wrap(source_stmt))
    assert errors == [], errors
    return find_all(tree, "Expression")[0]


def op_of(node: ParseNode) -> str:
    """Lexeme of the operator token directly under a binary node."""
    return node.children[1].token.lexeme


class TestValidGrammar(unittest.TestCase):
    def test_full_program_has_no_errors(self) -> None:
        src = """class A {
            public int id = 1;
            public int add(int a, int b) { int r = a + b * 2; return r; }
            public static void main() {
                int age = 20;
                if (age >= 18) { age = age + 1; } else { age = 0; }
                while (age > 0) { age = age - 1; }
                for (int i = 0; i < 5; i = i + 1) { age = add(age, i); }
            }
        }"""
        tree, errors = parse_src(src)
        self.assertEqual(errors, [])
        self.assertEqual(tree.label, "Program")

    def test_literals(self) -> None:
        for lit in ("42", "3.14", '"hi"', "true"):
            _, errors = parse_src(wrap(f"x = {lit};"))
            self.assertEqual(errors, [], lit)

    def test_parentheses(self) -> None:
        self.assertEqual(parse_src(wrap("x = (a + b) * c;"))[1], [])

    def test_unary(self) -> None:
        tree, errors = parse_src(wrap("x = -a; y = !b; z = - - c;"))
        self.assertEqual(errors, [])
        self.assertEqual(len(find_all(tree, "Unary")), 4)

    def test_array_access(self) -> None:
        tree, errors = parse_src(wrap("x = a[i + 1];"))
        self.assertEqual(errors, [])
        self.assertEqual(len(find_all(tree, "Postfix")), 1)

    def test_method_calls(self) -> None:
        for call in ("f()", "f(1)", "f(1, a + 2, g(3))"):
            _, errors = parse_src(wrap(f"x = {call};"))
            self.assertEqual(errors, [], call)

    def test_arg_list_children(self) -> None:
        tree, _ = parse_src(wrap("f(1, 2, 3);"))
        arg_list = find_all(tree, "ArgList")[0]
        self.assertEqual(len(find_all(arg_list, "Expression")), 3)

    def test_member_access(self) -> None:
        _, errors = parse_src(wrap("x = obj.field; y = obj.method(1);"))
        self.assertEqual(errors, [])

    def test_chained_postfix(self) -> None:
        _, errors = parse_src(wrap("x = a.b[0].c(1);"))
        self.assertEqual(errors, [])

    def test_expression_statement(self) -> None:
        self.assertEqual(parse_src(wrap("foo(1);"))[1], [])


class TestPrecedence(unittest.TestCase):
    def test_mul_binds_tighter_than_add(self) -> None:
        top = first_expr("x = 1 + 2 * 3;").children[0]
        self.assertEqual(top.label, "Additive")
        self.assertEqual(op_of(top), "+")
        self.assertEqual(top.children[2].label, "Multiplicative")

    def test_add_binds_tighter_than_relational(self) -> None:
        top = first_expr("x = a + 1 < b;").children[0]
        self.assertEqual(top.label, "Relational")
        self.assertEqual(top.children[0].label, "Additive")

    def test_relational_binds_tighter_than_equality(self) -> None:
        top = first_expr("x = a < b == c > d;").children[0]
        self.assertEqual(top.label, "Equality")
        self.assertEqual(top.children[0].label, "Relational")
        self.assertEqual(top.children[2].label, "Relational")

    def test_and_binds_tighter_than_or(self) -> None:
        top = first_expr("x = a || b && c;").children[0]
        self.assertEqual(top.label, "LogicalOr")
        self.assertEqual(top.children[2].label, "LogicalAnd")

    def test_left_associativity(self) -> None:
        top = first_expr("x = 1 - 2 - 3;").children[0]
        self.assertEqual(top.label, "Additive")
        self.assertEqual(top.children[0].label, "Additive")  # (1-2)-3
        self.assertEqual(top.children[2].label, "Primary")

    def test_parentheses_override_precedence(self) -> None:
        top = first_expr("x = (1 + 2) * 3;").children[0]
        self.assertEqual(top.label, "Multiplicative")
        self.assertEqual(top.children[0].label, "Primary")

    def test_unary_binds_tighter_than_mul(self) -> None:
        top = first_expr("x = -a * b;").children[0]
        self.assertEqual(top.label, "Multiplicative")
        self.assertEqual(top.children[0].label, "Unary")


class TestDanglingElse(unittest.TestCase):
    def test_else_binds_to_nearest_if(self) -> None:
        tree, errors = parse_src(wrap("if (a) if (b) x = 1; else x = 2;"))
        self.assertEqual(errors, [])
        outer = find_all(tree, "IfStmt")[0]
        self.assertFalse(any(c.label == "ELSE" for c in outer.children))
        inner = find_all(outer.children[-1], "IfStmt")[0]
        self.assertTrue(any(c.label == "ELSE" for c in inner.children))

    def test_if_else_with_blocks(self) -> None:
        _, errors = parse_src(wrap("if (a) { x = 1; } else { x = 2; }"))
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
