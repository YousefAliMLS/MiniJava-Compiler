# Mini Java Compiler (CSCI415 - Fall 2026)

A simple, hand-crafted compiler front-end for **Mini Java** built in Python using only the standard library (no external packages, no regex, no lexer/parser generators).

- **Phase 1: Lexical Analyzer** - Completed and simplified in `compiler/lexer.py` (original Phase 1 submission preserved in `Phase 1/`).
- **Phase 2: Syntax Analyzer** - To be implemented on branch `Phase-2` (`compiler/parse_tree.py`, `compiler/parser.py`).
- **Phase 3: Semantic Analyzer** - To be implemented on branch `Phase-3` (`compiler/symbol_table.py`, `compiler/semantic.py`).

---

## Project Structure

```text
CompilerProject/
├── Phase 1/                      # Preserved Phase 1 submission (code, 123 tests, samples, PDF report)
├── compiler/                     # Simplified compiler package
│   ├── __init__.py
│   └── lexer.py                  # Phase 1: Hand-crafted scanner (Input: source -> Output: tokens, errors)
├── tests/                        # Unit tests
│   └── test_lexer.py             # Phase 1 simplified lexer unit tests
├── main.py                       # CLI entry point (runs Phase 1; Members integrate Phases 2 & 3 here)
├── TEAM_TASK_ASSIGNMENTS.md      # 5-member task distribution, implementation guide, and git workflow
├── README.md                     # Project overview & run instructions
├── Project Guidelines phase2.pdf # Official Phase 2 specification
└── Project Guidelines phase3.pdf # Official Phase 3 specification
```

---

## How to Run (Current Phase 1 Baseline)

```bash
# Run the simplified Phase 1 Lexer on a source file
python3 main.py "Phase 1/tests/golden/lex/01_pdf_sample.mj" --phase lex

# Run simplified Phase 1 lexer unit tests
python3 -m unittest discover -s tests -v

# Run preserved original Phase 1 submission tests (123 tests)
cd "Phase 1" && python3 -m unittest discover -s tests
```

---

## Git Workflow (Quick Summary for Team 9)

- **`main`**: Stable Phase 1 baseline (final target after Phases 2 & 3 finish).
- **`Phase-2`**: Active integration branch for Phase 2 (Parser).
- **`Phase-3`**: Active integration branch for Phase 3 (Semantic Analyzer).

Every member pushes to a personal branch (e.g., `phase2-member2`, `phase3-member4`) and opens a Pull Request into `Phase-2` or `Phase-3` in the order listed in [TEAM_TASK_ASSIGNMENTS.md](TEAM_TASK_ASSIGNMENTS.md).

---

## Team 9

| Member | Full Name | University ID |
| :--- | :--- | :--- |
| Member 1 | Hamza Taher Essam | `231001880` |
| Member 2 | Mostafa Abd Elhamied Ismael | `231000842` |
| Member 3 (Lead) | Yousef Mahmoud Ali | `231001086` |
| Member 4 | Yosef Mohamed Yacoup | `231000016` |
| Member 5 | Youssef Hassan Nasr | `231000751` |

See `TEAM_TASK_ASSIGNMENTS.md` for Phase 2 & 3 task assignments, file ownership, and Git branching workflow (`Phase-2`, `Phase-3`, and `main`).
