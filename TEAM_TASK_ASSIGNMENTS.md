# Team 9 Task Assignments - Mini Java Compiler (Phases 1, 2, and 3)

**Course:** CSCI415 - Compiler Design (Fall 2026)  
**Team:** Team 9  
**Philosophy:** Simplicity first. Every module follows a direct `Input -> Processing -> Output` flow with zero external dependencies and no ready-made lexer/parser libraries.

---

## 1. Team Members and Phase 1 Contributions (Preserved in `Phase 1/`)

All original Phase 1 work has been preserved inside the `Phase 1/` directory so that every member's work and all 123 Phase 1 tests remain runnable (`cd "Phase 1" && python3 -m unittest discover -s tests`).

| Member | Full Name | University ID | Phase 1 Responsibilities (Preserved in `Phase 1/`) |
| :--- | :--- | :--- | :--- |
| **Member 1** | Hamza Taher Essam | `231001880` | `minijava/tokens.py`, `diagnostics.py`, `driver.py`, `__main__.py`, CLI driver and contract tests |
| **Member 2** | Mostafa Abd Elhamied Ismael | `231000842` | `minijava/lexer.py`, `tests/test_lexer_core.py` (central lexer loop, whitespace, comments, delimiters) |
| **Member 3** | Yousef Mahmoud Ali (Team Leader) | `231001086` | `minijava/symbol_table.py`, `tests/test_symbol_table.py`, `samples/phase1_tests.txt`, `docs/phase1_report.pdf` |
| **Member 4** | Yosef Mohamed Yacoup | `231000016` | `minijava/scanner_ident_num.py`, `tests/test_scanner_ident_num.py`, `tests/test_pdf_examples.py` |
| **Member 5** | Youssef Hassan Nasr | `231000751` | `minijava/scanner_str_op.py`, `tests/test_scanner_str_op.py`, `tests/golden/lex/*` |

---

## 2. Phase 2 and Phase 3 Task Distribution

### Member 1: Hamza Taher Essam (ID: `231001880`) - Lexer Consolidation & Pipeline Integration Lead
- **Phase 2 Responsibilities:**
  - Maintain the consolidated, simplified Phase 1 lexer in `compiler/lexer.py` so it cleanly feeds tokens to Phase 2 without crashing on lexical errors.
  - Build and maintain the unified CLI driver in `main.py` connecting Phase 1 (`lex`) -> Phase 2 (`parse`) -> Phase 3 (`semantic`).
  - **How to do it:**
    - In `compiler/lexer.py`, keep `tokenize(source)` returning `(tokens, errors)` with an `EOF` token at the end, even if lexical errors occur.
    - In `main.py`, read the input file, call `tokenize()`, pass `tokens` to `parse()`, and print `=== Parse Tree ===` or `=== Syntax Errors ===` when `--phase parse` is used.
- **Phase 3 Responsibilities:**
  - Integrate Phase 3 output formatting in `main.py` (Success message, Symbol Table Dump, Annotated Parse Tree, Semantic Errors).
  - Lead final integration and end-to-end testing across all three phases.
  - **How to do it:**
    - In `main.py`, stop before semantic analysis if `syntax_errors` exist; otherwise call `analyze(tree)` and print `symtab.format_dump()` and `format_tree(annotated_tree, annotated=True)`.
    - Run `python3 -m unittest discover -s tests -v` and test `main.py` on all sample files before merging into `main`.
- **Owned Files:** `compiler/lexer.py`, `main.py`
- **Input -> Processing -> Output:**
  - `compiler/lexer.py`: Source string -> Character-by-character scanning -> `(list[Token], list[str])`
  - `main.py`: CLI file path + `--phase` flag -> Runs lexer, parser, semantic analyzer in order -> Formatted report + exit code
- **Dependencies:** Depends on `compiler/parser.py` (Members 2 & 4) and `compiler/semantic.py` (Members 4 & 5) exposing `parse()` and `analyze()`.
- **Deliverables:** Working `compiler/lexer.py`, working `main.py`, verified end-to-end execution on all test files.

---

### Member 2: Mostafa Abd Elhamied Ismael (ID: `231000842`) - Parse Tree & Structural Parser Lead
- **Phase 2 Responsibilities:**
  - Design and implement `compiler/parse_tree.py` (`ParseNode` and `format_tree()`).
  - Implement top-level and statement grammar rules in `compiler/parser.py`: `Program`, `ClassDecl`, `MemberList`, `Member`, `FieldDecl`, `MethodDecl`, `Modifiers`, `Type`, `ParamList`, `Block`, `Statement`, `VarDecl`, `AssignStmt`, `ExprStmt`, `IfStmt` (dangling-else), `WhileStmt`, `ForStmt`, `ReturnStmt`, and panic-mode error recovery (`_synchronize`).
  - **How to do it:**
    - Use `ParseNode(label, token, children)` where non-terminals hold `label` + `children` and terminals hold `token`.
    - Write one recursive method per grammar rule (`parse_program()`, `parse_class_decl()`, etc.). In `parse_if_stmt()`, greedily consume `ELSE` if present so it binds to the nearest `if`.
    - In `_expect()`, record `"Syntax Error: Expected ... at line X, column Y, but found ..."` and call `_synchronize()` to skip to `;`, `}`, or the next statement/member keyword.
- **Phase 3 Responsibilities:**
  - Ensure `ParseNode` supports semantic annotations (`data_type` and `symbol` fields) and that `format_tree(annotated=True)` displays them cleanly for Phase 3.
  - **How to do it:**
    - Keep `data_type: str | None = None` and `symbol: Any = None` on `ParseNode`, and append `[type: ...; symbol: ...]` in `format_tree()` when `annotated=True`.
- **Owned Files:** `compiler/parse_tree.py`, structural/statement methods in `compiler/parser.py`
- **Input -> Processing -> Output:**
  - `compiler/parse_tree.py`: Grammar rule labels, tokens, child nodes, optional annotations -> Tree storage -> Indented plain or annotated tree string.
  - `compiler/parser.py` (structure): `list[Token]` -> Recursive Descent parsing + panic-mode recovery -> `(ParseNode, list[str])`.
- **Dependencies:** Consumes `Token` and `TokenType` from `compiler/lexer.py` (Member 1). Coordinates with Member 4 on `parse_expression()` inside `compiler/parser.py`.
- **Deliverables:** `compiler/parse_tree.py`, core parser structure and recovery in `compiler/parser.py`.

---

### Member 3: Yousef Mahmoud Ali (ID: `231001086`, Team Leader) - Scoped Symbol Table, Test Deliverables & Reports
- **Phase 2 Responsibilities:**
  - Author the official Phase 2 input test file (`tests/phase2_tests.txt`) covering valid Mini Java programs and syntax errors.
  - Author the Phase 2 Technical Report (1-2 pages: formal EBNF grammar, recursive descent justification, parse tree structure, error recovery).
  - **How to do it:**
    - Include valid classes/methods/loops/expressions and intentional syntax errors (missing `;`, missing `if` condition) in `tests/phase2_tests.txt`, then verify with `python3 main.py tests/phase2_tests.txt --phase parse`.
- **Phase 3 Responsibilities:**
  - Upgrade the Phase 1 identifier table into the hierarchical, scoped Symbol Table in `compiler/symbol_table.py`.
  - Author the official Phase 3 input test file (`tests/phase3_tests.txt`) and the Phase 3 Technical Report (1-2 pages).
  - **How to do it:**
    - Implement `SymbolEntry` (name, kind, data_type, scope_name, line, column, param_types, return_type) and `Scope` (entries dict, parent pointer, children list).
    - Implement `enter_scope()`, `exit_scope()`, `define()` (returns existing entry on duplicate), `lookup()` (walks parent pointers), `lookup_in_class()`, and `format_dump()` (prints every scope recursively).
- **Owned Files:** `compiler/symbol_table.py`, `tests/phase2_tests.txt`, `tests/phase3_tests.txt`, `README.md`, `TEAM_TASK_ASSIGNMENTS.md`
- **Input -> Processing -> Output:**
  - `compiler/symbol_table.py`: Declarations and scope enter/exit calls -> Tree of `Scope` objects with parent links -> Lookup results + formatted Symbol Table Dump.
- **Dependencies:** Independent of parser internals; consumed by Members 4 and 5 in `compiler/semantic.py`.
- **Deliverables:** `compiler/symbol_table.py`, `tests/phase2_tests.txt`, `tests/phase3_tests.txt`, Phase 2 and Phase 3 reports.

---

### Member 4: Yosef Mohamed Yacoup (ID: `231000016`) - Expression Parsing & Identifier/Scope Semantics
- **Phase 2 Responsibilities:**
  - Implement the complete expression grammar in `compiler/parser.py`: `Expression`, `LogicalOr`, `LogicalAnd`, `Equality`, `Relational`, `Additive`, `Multiplicative`, `Unary`, `Postfix` (array access, method calls, member access), `Primary`, and `ArgList`.
  - Write unit tests for Phase 2 in `tests/test_parser.py` (valid grammar, operator precedence, dangling-else).
  - **How to do it:**
    - Use precedence-climbing levels (lowest `||` -> `&&` -> `==, !=` -> `<, <=, >, >=` -> `+, -` -> `*, /, %` -> unary `!, +, -` -> postfix `[], (), .` -> primary) with `while` loops to avoid left-recursion.
- **Phase 3 Responsibilities:**
  - Implement Pass 1 (class, field, method registration) and Identifier/Scope Verification in `compiler/semantic.py`.
  - **How to do it:**
    - In Pass 1, register all classes, fields, and methods before checking bodies, and verify `public static void main` exists.
    - In Pass 2, enter/exit scopes for methods, `Block`, and `ForStmt`; check declaration-before-use via `symtab.lookup()`; allow local variables to shadow class fields while rejecting duplicate locals/parameters in the same method.
- **Owned Files:** Expression methods in `compiler/parser.py`, Pass 1 and identifier/scope methods in `compiler/semantic.py`, `tests/test_parser.py`
- **Input -> Processing -> Output:**
  - Expressions in `compiler/parser.py`: Tokens -> Precedence-climbing recursive descent -> Expression `ParseNode` subtree.
  - Identifier checks in `compiler/semantic.py`: `ParseNode` tree -> Symbol registration & scope traversal via `SymbolTable` -> Symbol links on nodes + identifier/scope errors.
- **Dependencies:** Coordinates with Member 2 on `compiler/parser.py` and Member 3 on `compiler/symbol_table.py`.
- **Deliverables:** Expression parser methods, `tests/test_parser.py`, identifier/scope checking in `compiler/semantic.py`.

---

### Member 5: Youssef Hassan Nasr (ID: `231000751`) - Type Checking & Error Recovery Verification
- **Phase 2 Responsibilities:**
  - Verify lexer compatibility in `tests/test_lexer.py` and add syntax error detection / panic-mode recovery tests in `tests/test_parser.py`.
  - **How to do it:**
    - Test missing semicolons, empty `if ()` conditions, and verify that lexical errors do not crash `parse()`.
- **Phase 3 Responsibilities:**
  - Implement all Type Checking rules and Parse Tree type annotations in `compiler/semantic.py`, and write `tests/test_semantic.py`.
  - **How to do it:**
    - Infer literal types (`NUMBER` without `.` -> `int`, with `.` -> `float`, `"..."` -> `String`, `'c'` -> `char`, `BOOLEAN` -> `boolean`).
    - Implement `is_compatible(target, value)` allowing same type or `int -> float` widening (disallowing `float -> int`).
    - Check arithmetic (`MATHOP` -> `float` if either operand is `float`, else `int`), comparisons (`LOGOP` -> `boolean`), `if`/`while`/`for` conditions (`boolean`), return types/paths, method call arguments, and `int` array indices.
    - Propagate `"error"` type on invalid expressions so one mistake does not trigger cascading errors.
- **Owned Files:** Type checking methods in `compiler/semantic.py`, `tests/test_lexer.py`, `tests/test_semantic.py`
- **Input -> Processing -> Output:**
  - Type checking in `compiler/semantic.py`: `ParseNode` + `SymbolTable` -> Bottom-up type inference & rule validation -> Annotated `ParseNode` (`data_type`) + type error list.
- **Dependencies:** Coordinates with Member 3 (`compiler/symbol_table.py`) and Member 4 (`compiler/semantic.py`).
- **Deliverables:** Type checking logic in `compiler/semantic.py`, `tests/test_lexer.py`, `tests/test_semantic.py`.

---

## 3. Coordination & Shared File Ownership Rules

To prevent merge conflicts, only two files are shared between two members:
1. **`compiler/parser.py`** (shared by **Member 2** and **Member 4**):
   - Member 2 owns lines covering top-level structure, statements, and `_synchronize`.
   - Member 4 owns the expression section (`parse_expression` through `parse_arg_list`).
2. **`compiler/semantic.py`** (shared by **Member 4** and **Member 5**):
   - Member 4 owns Pass 1 registration and identifier/scope checks.
   - Member 5 owns expression type inference, operator/condition/return/array/call type checking, and `is_compatible`.

**Integration and Final Testing Lead:** **Member 1 (Hamza Taher Essam)** runs full integration verification via `main.py` and `python3 -m unittest discover -s tests`, coordinated with **Member 3 (Yousef Mahmoud Ali, Team Leader)** before submission.

---

## 4. Git Branching & Submission Workflow

The repository uses three main branches:
- **`main`**: Contains the stable Phase 1 baseline and will receive the final merged Phase 2 and Phase 3 work.
- **`Phase-2`**: Active branch for all Phase 2 (Syntax Analyzer) work.
- **`Phase-3`**: Active branch for all Phase 3 (Semantic Analyzer) work.

### How Each Member Should Work
1. **Pull the branch for the phase you are working on:**
   ```bash
   git checkout Phase-2
   git pull origin Phase-2
   ```
   *(Use `Phase-3` when working on Phase 3.)*
2. **Work only on your assigned files** listed in Section 2, then run the tests:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
3. **Commit and push your changes to that phase branch:**
   ```bash
   git add <your-files>
   git commit -m "feat(phase2): <short description>"
   git push origin Phase-2
   ```
4. **Final Merge into `main`:**
   Once all Phase 2 and Phase 3 work is complete and tested, **Member 1** and **Member 3** merge `Phase-2` and `Phase-3` into `main` so `main` holds the complete, working Phases 1-3 compiler.
