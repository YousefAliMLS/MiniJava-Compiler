# Mini Java Compiler (CSCI415 - Fall 2026)

A simple, hand-crafted three-phase compiler front-end for **Mini Java** built in Python using only the standard library (no external packages, no regex, no lexer/parser generators).

- **Phase 1: Lexical Analyzer** - Converts source code into tokens (`compiler/lexer.py`; original Phase 1 deliverables archived in `Phase 1/`).
- **Phase 2: Syntax Analyzer** - Recursive Descent Parser that validates Mini Java grammar, recovers from syntax errors, and builds a Parse Tree (`compiler/parser.py`, `compiler/parse_tree.py`).
- **Phase 3: Semantic Analyzer** - Hierarchical scoped Symbol Table and type/scope checker that outputs a Symbol Table Dump and Annotated Parse Tree (`compiler/symbol_table.py`, `compiler/semantic.py`).

---

## Project Structure

```text
CompilerProject/
├── Phase 1/                      # Complete preserved Phase 1 submission (code, 123 tests, samples, PDF report)
├── compiler/                     # Simplified compiler implementation (Phases 1, 2, 3)
│   ├── __init__.py
│   ├── lexer.py                  # Phase 1: Hand-crafted scanner (Input: source -> Output: tokens, errors)
│   ├── parse_tree.py             # Phase 2/3: ParseNode and tree printer (plain & annotated)
│   ├── parser.py                 # Phase 2: Recursive Descent Parser + panic-mode recovery
│   ├── symbol_table.py           # Phase 3: Hierarchical scoped Symbol Table + dump formatter
│   └── semantic.py               # Phase 3: Scope, name, and type checker + tree annotator
├── tests/                        # Unit tests & deliverable test input files
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_semantic.py
│   ├── phase2_tests.txt          # Phase 2 test programs (valid + syntax errors)
│   └── phase3_tests.txt          # Phase 3 test programs (valid + semantic errors)
├── main.py                       # Single CLI entry point for Phases 1, 2, and 3
├── TEAM_TASK_ASSIGNMENTS.md      # 5-member task distribution and ownership guide
├── Project Guidelines phase2.pdf # Official Phase 2 specification
└── Project Guidelines phase3.pdf # Official Phase 3 specification
```

---

## How to Run

Run the compiler on any Mini Java source file using `main.py`:

```bash
# Run Phase 1 (Lexical Analysis)
python3 main.py tests/phase2_tests.txt --phase lex

# Run Phase 2 (Lexical + Syntax Analysis + Parse Tree)
python3 main.py tests/phase2_tests.txt --phase parse

# Run Phase 3 (Full Pipeline: Lexer + Parser + Semantic Analysis + Symbol Table + Annotated Tree)
python3 main.py tests/phase3_tests.txt --phase semantic
```

## How to Run Tests

```bash
# Run simplified Phase 1, 2, and 3 unit tests (18 tests)
python3 -m unittest discover -s tests -v

# Run preserved original Phase 1 submission tests (123 tests)
cd "Phase 1" && python3 -m unittest discover -s tests
```

---

## Team 9

| Member | Full Name | University ID |
| :--- | :--- | :--- |
| Member 1 | Hamza Taher Essam | `231001880` |
| Member 2 | Mostafa Abd Elhamied Ismael | `231000842` |
| Member 3 (Lead) | Yousef Mahmoud Ali | `231001086` |
| Member 4 | Yosef Mohamed Yacoup | `231000016` |
| Member 5 | Youssef Hassan Nasr | `231000751` |

See `TEAM_TASK_ASSIGNMENTS.md` for full role and file ownership details.
