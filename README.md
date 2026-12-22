# Mini Java Compiler (CSCI415 - Fall 2026)

A simple, hand-crafted three-phase compiler front-end for **Mini Java** built in Python using only the standard library (no external packages, no regex, no lexer/parser generator libraries).

- **Phase 1: Lexical Analyzer** - Hand-crafted scanner in `compiler/lexer.py` (original Phase 1 submission preserved in `Phase 1/`).
- **Phase 2: Syntax Analyzer** - Recursive Descent Parser with panic-mode error recovery and Parse Tree generation in `compiler/parser.py` and `compiler/parse_tree.py`.
- **Phase 3: Semantic Analyzer** - Hierarchical scoped Symbol Table, name/scope resolution, type checking, and Annotated Parse Tree output in `compiler/symbol_table.py` and `compiler/semantic.py`.

---

## Project Structure

```text
CompilerProject/
|-- Phase 1/                      # Archived original Phase 1 submission (123 tests, report, ZIP)
|-- compiler/                     # Active unified compiler (Phases 1, 2, and 3)
|   |-- __init__.py
|   |-- lexer.py                  # Phase 1: Scanner (source -> tokens, lexical errors)
|   |-- parse_tree.py             # Phase 2/3: ParseNode and tree formatter (plain & annotated)
|   |-- parser.py                 # Phase 2: Recursive Descent Parser + panic-mode recovery
|   |-- symbol_table.py           # Phase 3: Hierarchical scoped Symbol Table + dump formatter
|   `-- semantic.py               # Phase 3: Pass 1 registration, scope/name checks, type checking
|-- tests/                        # Automated unit tests and deliverable test input files
|   |-- test_lexer.py             # Phase 1 lexer unit tests (8 tests)
|   |-- test_parser.py            # Phase 2 parser unit tests (23 tests)
|   |-- test_semantic.py          # Phase 3 semantic unit tests (9 tests)
|   |-- phase2_tests.txt          # Phase 2 test programs (valid + syntax errors)
|   `-- phase3_tests.txt          # Phase 3 test programs (valid + semantic errors)
|-- docs/                         # Technical reports (1-2 pages each)
|   |-- phase2_report.md
|   |-- phase2_report.pdf
|   |-- phase3_report.md
|   `-- phase3_report.pdf
|-- main.py                       # Single CLI entry point for Phases 1, 2, and 3
|-- Sample.mj                     # Official Phase 3 PDF sample (3 semantic errors)
|-- TEAM_TASK_ASSIGNMENTS.md      # Team 9 member roles and ownership record
|-- Project Guidelines phase2.pdf # Official Phase 2 specification
`-- Project Guidelines phase3.pdf # Official Phase 3 specification
```

---

## How to Run

Run the compiler on any Mini Java file using `main.py` with `--phase {lex,parse,semantic}`:

```bash
# Phase 1: Lexical Analysis
python3 main.py "Phase 1/tests/golden/lex/01_pdf_sample.mj" --phase lex

# Phase 2: Syntax Analysis (Parse Tree + Syntax Errors)
python3 main.py "Phase 1/tests/golden/lex/01_pdf_sample.mj" --phase parse
python3 main.py tests/phase2_tests.txt --phase parse

# Phase 3: Full Pipeline (Lexer -> Parser -> Semantic Analyzer)
python3 main.py "Phase 1/tests/golden/lex/01_pdf_sample.mj" --phase semantic
python3 main.py Sample.mj --phase semantic
python3 main.py tests/phase3_tests.txt --phase semantic
```

## How to Run Automated Tests

```bash
# Run all Phases 1-3 unit tests (40 tests)
python3 -m unittest discover -s tests -v

# Run archived Phase 1 submission tests (123 tests)
cd "Phase 1" && python3 -m unittest discover -s tests
```

---

## Team 9

| Member | Full Name | University ID | Phase 2 & 3 Responsibilities |
| :--- | :--- | :--- | :--- |
| Member 1 | Hamza Taher Essam | `231001880` | Lexer consolidation & CLI pipeline integration (`compiler/lexer.py`, `main.py`) |
| Member 2 | Mostafa Abd Elhamied Ismael | `231000842` | Parse Tree & structural/statement parser (`compiler/parse_tree.py`, `compiler/parser.py`) |
| Member 3 (Lead) | Yousef Mahmoud Ali | `231001086` | Scoped Symbol Table, test files & reports (`compiler/symbol_table.py`, `tests/phase2_tests.txt`, `tests/phase3_tests.txt`, `docs/`) |
| Member 4 | Yosef Mohamed Yacoup | `231000016` | Expression parser, Pass 1 & identifier/scope checks (`compiler/parser.py`, `compiler/semantic.py`, `tests/test_parser.py`) |
| Member 5 | Youssef Hassan Nasr | `231000751` | Type checking, tree annotations & verification tests (`compiler/semantic.py`, `tests/test_lexer.py`, `tests/test_parser.py`, `tests/test_semantic.py`) |

See [TEAM_TASK_ASSIGNMENTS.md](TEAM_TASK_ASSIGNMENTS.md) for full details and Phase 1 contribution history.
