"""Mini Java Compiler CLI Entry Point.

Currently runs Phase 1 (Lexical Analysis) using compiler/lexer.py.
Member 1 will integrate Phase 2 (Parser) and Phase 3 (Semantic Analyzer) here
once Phases 2 and 3 are implemented.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from compiler.lexer import TokenType, tokenize


def run_compiler(source: str, phase: str = "lex") -> tuple[str, int]:
    """Run the Mini Java compiler up to the requested phase."""
    tokens, lex_errors = tokenize(source)

    if phase != "lex":
        return (
            f"Phase '{phase}' is not implemented yet. Run with --phase lex for Phase 1.",
            2,
        )

    sections: list[str] = []
    token_lines = [t.format() for t in tokens if t.type is not TokenType.EOF]
    sections.append("=== Tokens ===\n" + ("\n".join(token_lines) if token_lines else "(none)"))
    sections.append("=== Lexical Errors ===\n" + ("\n".join(lex_errors) if lex_errors else "(none)"))

    if lex_errors:
        sections.append(f"=== Result ===\nLexical analysis failed with {len(lex_errors)} error(s).")
        return "\n\n".join(sections), 1

    sections.append("=== Result ===\nLexical analysis completed successfully with no errors.")
    return "\n\n".join(sections), 0


def main(argv: list[str] | None = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Mini Java Compiler (Phase 1 Baseline; ready for Phase 2 & Phase 3 integration)"
    )
    arg_parser.add_argument("source", help="Path to the Mini Java source file")
    arg_parser.add_argument(
        "--phase",
        choices=["lex", "parse", "semantic"],
        default="lex",
        help="Run compiler up to the specified phase (default: lex)",
    )
    args = arg_parser.parse_args(argv)

    path = Path(args.source)
    if not path.is_file():
        print(f"Error: Source file not found: {args.source}", file=sys.stderr)
        return 2

    source_code = path.read_text(encoding="utf-8-sig")
    output, code = run_compiler(source_code, phase=args.phase)
    print(output)
    return code


if __name__ == "__main__":
    sys.exit(main())
