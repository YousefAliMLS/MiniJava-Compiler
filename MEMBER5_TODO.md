# Member 5 (Youssef Nasr) - Phase 3 Missing Tasks

Your Phase 2 work is complete (`31/31` lexer and parser tests pass).
On `Phase-3`, `tests/test_semantic.py` currently has **6 failures out of 8** because your Phase 3 implementation in `compiler/semantic.py` is missing.

## 1. Implement Type Checking in `compiler/semantic.py`

Member 4 already implemented Pass 1 (registration) and identifier/scope checks in `compiler/semantic.py`. Add your Phase 3 type-checking logic there:

1. **Literal Type Inference:**
   - `NUMBER` without `.` -> `int`
   - `NUMBER` with `.` -> `float`
   - `STRING` in `"..."` -> `String`
   - `STRING` in `'...'` (1 char or 1 escape) -> `char`
   - `BOOLEAN` -> `boolean`
2. **Type Compatibility (`is_compatible(target, value)`):**
   - Same types match.
   - `int` widens to `float` (`float` to `int` is an error).
   - `"error"` (`ERROR_TYPE`) matches anything to avoid cascading errors.
3. **Declarations and Assignments:**
   - Check variable/field initializer type against declared type.
   - Check `target = expr;` compatibility (including array element assignments `arr[i] = expr`).
4. **Operators:**
   - Arithmetic (`+`, `-`, `*`, `/`, `%`): require `int` or `float`; result is `float` if either operand is `float`, else `int`.
   - Relational (`<`, `<=`, `>`, `>=`): require `int` or `float`; result is `boolean`.
   - Equality (`==`, `!=`): require compatible operands; result is `boolean`.
   - Logical (`&&`, `||`, `!`): require `boolean`; result is `boolean`.
   - Unary (`+`, `-`): require `int` or `float`; result keeps operand type.
5. **Control Flow Conditions:**
   - `if`, `while`, and `for` conditions must have type `boolean`.
6. **Return Checks:**
   - `void` methods must not return a value.
   - Non-void methods must return a compatible type and return a value on all control paths.
7. **Method Calls and Array Indexing:**
   - Argument count and types must match declared method parameters.
   - Array index must be `int`, and indexing may only target array types (`T[]`), returning `T`.
8. **Tree Annotations:**
   - Set `node.data_type` on expressions and literal nodes so `format_tree(annotated_tree, annotated=True)` prints `[type: ...]`.

## 2. Fix 2 String Mismatches in `tests/test_semantic.py`

Align these two test assertions with Member 4's `compiler/semantic.py`:
- `test_valid_program_with_widening_and_annotations`: Member 4's scope names are `[Scope: Student]` and `[Scope: Student.main]` (not `[Scope: class Student]` / `[Scope: method main]`).
- `test_missing_main_entry_point`: Member 4's error message is `"Semantic Error: Program has no entry point 'public static void main' in any class."`.

## 3. Verify and Push

Run these commands inside `CompilerProject` on branch `Phase-3`:

```bash
python3 -m unittest discover -s tests -v
python3 main.py tests/phase3_tests.txt --phase semantic
```

All **39/39** unit tests must pass (`OK`), and `main.py` on `tests/phase3_tests.txt` must report all 7 semantic errors. Then push your changes to `Phase-3`.
