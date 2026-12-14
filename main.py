"""Mini Java Compiler CLI Entry Point (Phases 1, 2, and 3).

Input:  Path to a Mini Java source file and optional --phase flag.
Processing: Runs the compiler pipeline sequentially:
            Phase 1 (Lexer) -> Phase 2 (Parser) -> Phase 3 (Semantic Analyzer).
Output: Formatted results (Tokens, Parse Tree, Symbol Table Dump,
        Annotated Parse Tree, and any Lexical/Syntax/Semantic Errors).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from compiler.lexer import TokenType, tokenize
from compiler.parse_tree import format_tree
from compiler.parser import parse
from compiler.semantic import analyze


def run_compiler(source: str, phase: str = "semantic") -> tuple[str, int]:
    """Run the Mini Java compiler up to the requested phase.

    Returns:
        (output_text, exit_code) where exit_code is 0 on success and 1 on errors.
    """
    sections: list[str] = []

    # --- Phase 1: Lexical Analysis ---
    tokens, lex_errors = tokenize(source)

    if phase == "lex":
        token_lines = [t.format() for t in tokens if t.type is not TokenType.EOF]
        sections.append("=== Tokens ===\n" + ("\n".join(token_lines) if token_lines else "(none)"))
        sections.append("=== Lexical Errors ===\n" + ("\n".join(lex_errors) if lex_errors else "(none)"))
        if lex_errors:
            sections.append(f"=== Result ===\nLexical analysis failed with {len(lex_errors)} error(s).")
            return "\n\n".join(sections), 1
        sections.append("=== Result ===\nLexical analysis completed successfully with no errors.")
        return "\n\n".join(sections), 0

    if lex_errors:
        sections.append("=== Lexical Errors ===\n" + "\n".join(lex_errors))

    # --- Phase 2: Syntax Analysis ---
    tree, syntax_errors = parse(tokens)

    if phase == "parse":
        if syntax_errors:
            sections.append("=== Syntax Errors ===\n" + "\n".join(syntax_errors))
            sections.append(f"=== Result ===\nSyntax Analysis failed with {len(syntax_errors)} error(s).")
            return "\n\n".join(sections), 1
        if lex_errors:
            sections.append(f"=== Result ===\nLexical errors detected ({len(lex_errors)}). Syntax structure parsed.")
            sections.append("=== Parse Tree ===\n" + format_tree(tree, annotated=False))
            return "\n\n".join(sections), 1
        sections.append("=== Result ===\nSyntax Analysis Successful.")
        sections.append("=== Parse Tree ===\n" + format_tree(tree, annotated=False))
        return "\n\n".join(sections), 0

    if syntax_errors:
        sections.append("=== Syntax Errors ===\n" + "\n".join(syntax_errors))
        sections.append(
            f"=== Result ===\nCompilation stopped before Semantic Analysis due to {len(syntax_errors)} syntax error(s)."
        )
        return "\n\n".join(sections), 1

    # --- Phase 3: Semantic Analysis ---
    symtab, annotated_tree, semantic_errors = analyze(tree)

    if semantic_errors:
        sections.append("=== Semantic Errors ===\n" + "\n".join(semantic_errors))
        sections.append(f"=== Result ===\nSemantic Analysis failed with {len(semantic_errors)} error(s).")
        return "\n\n".join(sections), 1

    if lex_errors:
        sections.append(f"=== Result ===\nSemantic checks passed, but {len(lex_errors)} lexical error(s) occurred.")
        sections.append("=== Symbol Table Dump ===\n" + symtab.format_dump())
        sections.append("=== Annotated Parse Tree ===\n" + format_tree(annotated_tree, annotated=True))
        return "\n\n".join(sections), 1

    sections.append("=== Result ===\nSemantic Analysis Successful. Program is valid.")
    sections.append("=== Symbol Table Dump ===\n" + symtab.format_dump())
    sections.append("=== Annotated Parse Tree ===\n" + format_tree(annotated_tree, annotated=True))
    return "\n\n".join(sections), 0


def main(argv: list[str] | None = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Mini Java Compiler (Phase 1: Lexer, Phase 2: Parser, Phase 3: Semantic Analyzer)"
    )
    arg_parser.add_argument("source", help="Path to the Mini Java source file")
    arg_parser.add_argument(
        "--phase",
        choices=["lex", "parse", "semantic"],
        default="semantic",
        help="Run compiler up to the specified phase (default: semantic)",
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
