"""Unit tests for Phase 3 Semantic Analyzer (compiler/symbol_table.py & semantic.py)."""
from __future__ import annotations

import unittest

from compiler.lexer import tokenize
from compiler.parse_tree import format_tree
from compiler.parser import parse
from compiler.semantic import analyze


class TestSemanticAnalyzer(unittest.TestCase):
    def _analyze_source(self, source: str):
        tokens, lex_errors = tokenize(source)
        self.assertEqual(lex_errors, [], f"Unexpected lexical errors: {lex_errors}")
        tree, syntax_errors = parse(tokens)
        self.assertEqual(syntax_errors, [], f"Unexpected syntax errors: {syntax_errors}")
        annotated_tree, symtab, errors = analyze(tree)
        return symtab, annotated_tree, errors

    def test_valid_program_with_widening_and_annotations(self) -> None:
        source = """class Student {
    public int id = 1;
    public float compute(int a, float b) {
        float res = a + b;
        return res;
    }
    public static void main(String[] args) {
        int age = 20;
        float grade = 85;
        char letter = 'A';
        String name = "Ali";
        boolean passed = grade >= 50 && age > 10;
        if (passed) {
            grade = compute(age, grade);
        }
    }
}"""
        symtab, annotated_tree, errors = self._analyze_source(source)
        self.assertEqual(errors, [])

        dump = symtab.format_dump()
        self.assertIn("[Scope: global]", dump)
        self.assertIn("[Scope: Student]", dump)
        self.assertIn("[Scope: Student.main]", dump)
        self.assertIn("Name: grade, Kind: variable, Type: float", dump)

        tree_text = format_tree(annotated_tree, annotated=True)
        self.assertIn("[type: int]", tree_text)
        self.assertIn("[type: float", tree_text)
        self.assertIn("symbol: compute", tree_text)

    def test_pdf_phase3_sample_three_errors(self) -> None:
        """Exact sample from Project Guidelines phase3.pdf (page 4)."""
        source = """class Student {
    public static void main() {
        int age = 20;
        String name = "Ali";
        age = "Ali";
        if (age) {
            total = 5;
        }
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 3)
        self.assertTrue(any("Type mismatch" in e and "age" in e for e in errors))
        self.assertTrue(any("Condition in 'if' statement must be of type boolean" in e for e in errors))
        self.assertTrue(any("Undeclared variable 'total'" in e for e in errors))

    def test_scope_lifetime_for_loop_and_block(self) -> None:
        source = """class ScopeTest {
    public static void main() {
        for (int i = 0; i < 5; i = i + 1) {
            int inside = i;
        }
        int x = i;
        int y = inside;
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("Undeclared variable 'i'" in e for e in errors))
        self.assertTrue(any("Undeclared variable 'inside'" in e for e in errors))

    def test_redeclaration_vs_field_shadowing(self) -> None:
        source = """class ShadowTest {
    public int value = 10;
    public void test(int param) {
        int value = 20;
        int param = 30;
        int x = 1;
        int x = 2;
    }
    public static void main() {
        test(5);
    }
}"""
        _, _, errors = self._analyze_source(source)
        # Shadowing field 'value' is valid; redeclaring 'param' and 'x' are errors.
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("'param' is already declared" in e for e in errors))
        self.assertTrue(any("'x' is already declared" in e for e in errors))

    def test_missing_main_entry_point(self) -> None:
        source = """class NoMain {
    public int helper() {
        return 1;
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertIn("Program has no entry point 'public static void main'", errors[0])

    def test_return_type_and_missing_return_path(self) -> None:
        source = """class ReturnTest {
    public void badVoid() {
        return 5;
    }
    public int badType() {
        return "hello";
    }
    public int missingReturn(boolean flag) {
        if (flag) {
            return 1;
        }
    }
    public static void main() {
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 3)
        self.assertTrue(any("Void method 'badVoid' must not return a value" in e for e in errors))
        self.assertTrue(any("Return type mismatch" in e for e in errors))
        self.assertTrue(any("must return a value on all paths" in e for e in errors))

    def test_method_call_and_array_checks(self) -> None:
        source = """class CallAndArray {
    public int add(int a, int b) {
        return a + b;
    }
    public static void main(String[] args) {
        int x = add(1);
        int y = add(1, "two");
        int z = unknownMethod();
        int notArray = 5;
        String s = args[1.5];
        int bad = notArray[0];
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 5)
        self.assertTrue(any("expects 2 argument(s), but got 1" in e for e in errors))
        self.assertTrue(any("Argument 2 of method 'add'" in e for e in errors))
        self.assertTrue(any("Undeclared method 'unknownMethod'" in e for e in errors))
        self.assertTrue(any("Array index must be of type int" in e for e in errors))
        self.assertTrue(any("Indexing applied to non-array type int" in e for e in errors))

    def test_float_to_int_narrowing_disallowed(self) -> None:
        source = """class Narrowing {
    public static void main() {
        int a = 3.14;
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 1)
        self.assertIn("Type mismatch", errors[0])

    def test_operators_conditions_and_calls_on_objects(self) -> None:
        source = """class Box {
    public int size;
    public int get() { return size; }
}
class Main {
    public static void main() {
        Box b;
        int a = b.get();
        boolean c = 1 && true;
        int d = "x" * 2;
        while (a) { a = a - 1; }
        for (int i = 0; i + 1; i = i + 1) { }
        a.get();
        int e = Box;
        char f = 'ab';
        b.get(1);
    }
}"""
        _, _, errors = self._analyze_source(source)
        self.assertEqual(len(errors), 8, errors)


if __name__ == "__main__":
    unittest.main()