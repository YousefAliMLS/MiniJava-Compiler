# Mini Java Compiler - Phase 3 Technical Report: Semantic Analyzer

**Course:** CSCI415 - Compiler Design (Fall 2026)  
**Team:** Team 9  
**Deliverable:** Phase 3 Report (Semantic Analysis)  
**Implementation:** Python (Standard Library Only, No External Libraries)

### Team 9 Members
- **Member 1:** Hamza Taher Essam (ID: 231001880) - Pipeline Integration & CLI (`main.py`, `compiler/lexer.py`)
- **Member 2:** Mostafa Abd Elhamied Ismael (ID: 231000842) - Annotated Parse Tree Support (`compiler/parse_tree.py`)
- **Member 3:** Yousef Mahmoud Ali (ID: 231001086) - Team Leader, Scoped Symbol Table, Tests, and Reports (`compiler/symbol_table.py`, `tests/phase3_tests.txt`, `docs/phase3_report.pdf`)
- **Member 4:** Yosef Mohamed Yacoup (ID: 231000016) - Pass 1 Registration & Identifier/Scope Checks (`compiler/semantic.py`)
- **Member 5:** Youssef Hassan Nasr (ID: 231000751) - Type Inference, Type Checking & Semantic Tests (`compiler/semantic.py`, `tests/test_semantic.py`)

---

## 1. Symbol Table Design

The Phase 1 flat identifier table was upgraded into a hierarchical, scoped Symbol Table in `compiler/symbol_table.py` using three classes:

- **`SymbolEntry` (dataclass):** Stores `name`, `kind` (`class`, `field`, `method`, `parameter`, `variable`), `data_type` (`int`, `float`, `boolean`, `char`, `String`, `void`, arrays such as `String[]`, or class names), `scope_name`, `line`, `column`, `modifiers`, and for methods: `param_types` and `return_type`.
- **`Scope`:** Holds a dictionary of `entries` for that scope, a `parent` link to its enclosing scope, and a `children` list so all nested scopes are retained for the final dump. Supports `define()`, `lookup_local()`, and recursive parent-chain `lookup()`.
- **`SymbolTable`:** Manages `global_scope`, `current_scope`, and `class_scopes` (mapping each class name to its `Scope` for member lookup). Provides `enter_scope()`, `exit_scope()`, `define()`, `lookup()`, `lookup_current()`, `lookup_in_class()`, and `format_dump()`.

**Scope Hierarchy:**
`global` -> `<ClassName>` -> `<ClassName>.<methodName>` -> `block` / `for`.

Scopes are created on entering each class, method, block, or `for` loop, and popped when leaving. Variables declared inside a `block` or `for` loop cannot be resolved outside it.

---

## 2. Semantic Rules Checked

`compiler/semantic.py` runs three clean passes over the Phase 2 `ParseNode` tree:

### 2.1 Pass 1: Declarations and Entry Point
- Registers all classes in `global` scope and all fields and methods in their class scope.
- Rejects duplicate classes, duplicate fields within a class, and duplicate methods within a class.
- Verifies that every non-primitive type refers to a declared class.
- Requires at least one class to declare the entry point `public static void main`.

### 2.2 Pass 2: Name Resolution and Scope Rules
- **Declaration Before Use:** Every identifier in expressions and assignments must exist in the current or an enclosing scope. Field/local initializers are checked before the new variable is added to scope, so `int x = x + 1;` is rejected.
- **Scope Lifetime:** Variables declared inside a `for` loop or `{ ... }` block are inaccessible after leaving that scope.
- **Redeclaration and Shadowing:** Rejects duplicate parameters and duplicate locals anywhere within the same method's active scopes. A local variable is allowed to shadow a class field.
- **Method and Member Resolution:** Confirms called methods exist (direct `foo()` or qualified `obj.method()`) and rejects calling non-methods or using method names as variables.

### 2.3 Pass 3: Type Inference and Type Checking
- **Literal Typing:** `NUMBER` without `.` is `int`; `NUMBER` with `.` is `float`; double-quoted `STRING` is `String`; single-quoted single character (or single escape like `\n`) is `char`; `BOOLEAN` is `boolean`.
- **Compatibility (`is_compatible`):** Types match if identical, or if widening `int` to `float`. Narrowing `float` to `int` is an error.
- **Declarations and Assignments:** Field initializers, variable initializers, and assignment RHS values (including `arr[i] = expr`) must be compatible with the target type.
- **Operators:** Arithmetic (`+`, `-`, `*`, `/`, `%`) requires numeric operands and yields `float` if either operand is `float`, else `int`. Relational (`<`, `<=`, `>`, `>=`) requires numeric operands and yields `boolean`. Equality (`==`, `!=`) requires compatible non-void operands and yields `boolean`. Logical (`&&`, `||`, `!`) requires `boolean` operands and yields `boolean`. Unary `+`/`-` requires numeric operands. (No String concatenation with `+` is permitted.)
- **Conditions:** `if`, `while`, and `for` conditions must have type `boolean`.
- **Return Checks:** `void` methods cannot return a value; non-void methods must return a compatible value and guarantee a `return` on all control paths (e.g., an `if` without `else` does not guarantee return).
- **Method Calls and Arrays:** Argument count and types must match the method signature. Array indexing requires an array target (`T[]`) and an `int` index expression, yielding `T`.

---

## 3. Semantic Error Detection, Recovery, and Output

- **Error Format:** Every error includes the rule violated and the 1-based line and column of the offending token (except program-wide missing `main`).
- **Examples (from `Sample.mj` and `tests/phase3_tests.txt`):**
  - `Semantic Error: Type mismatch: Variable 'age' is declared as int, but a String value was provided at line 5, column 15.`
  - `Semantic Error: Condition in 'if' statement must be of type boolean, found int at line 6, column 13.`
  - `Semantic Error: Undeclared variable 'total' at line 7, column 13.`
  - `Semantic Error: Return type mismatch: method 'badReturn' returns int, but found String at line 30, column 16.`
  - `Semantic Error: Variable 'age' is already declared in this scope at line 40, column 13 (first declared at line 34).`
- **Cascading Prevention:** Invalid or undeclared expressions receive the special type `ERROR_TYPE` (`"error"`). `is_compatible()` and operator checks treat `"error"` as compatible so a single mistake does not trigger secondary errors.
- **Output:** `main.py --phase semantic` outputs:
  1. `=== Symbol Table Dump ===` (all scopes and entries via `symtab.format_dump()`).
  2. `=== Annotated Parse Tree ===` (nodes annotated with `[type: ...; symbol: ...]` via `format_tree(tree, annotated=True)`).
  3. `=== Semantic Errors ===` and `=== Result ===`.

**Verification:** All 40 automated unit tests (`test_lexer.py`, `test_parser.py`, `test_semantic.py`) pass, `01_pdf_sample.mj` succeeds with 0 errors across all 3 phases, `Sample.mj` reports all 3 expected PDF errors, `tests/phase2_tests.txt` reports all 3 syntax errors, and `tests/phase3_tests.txt` reports all 7 semantic errors.
