"""Mini Java Compiler CLI Entry Point.

Supports Phase 1 (lex), Phase 2 (parse), and Phase 3 (semantic) via --phase.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from compiler.lexer import Token, TokenType, tokenize


def _load_parser() -> Any:
    from compiler import parser  # type: ignore[import-not-found]

    return parser


def _load_semantic() -> Any:
    from compiler import semantic  # type: ignore[import-not-found]

    return semantic


def _load_format_tree() -> Any:
    from compiler.parse_tree import format_tree  # type: ignore[import-not-found]

    return format_tree


def _unpack_parse_result(result: Any) -> tuple[Any, list[str]]:
    if isinstance(result, tuple) and len(result) == 2:
        tree, errors = result
        return tree, list(errors or [])
    tree = getattr(result, "tree", getattr(result, "parse_tree", result))
    errors = list(getattr(result, "errors", getattr(result, "syntax_errors", [])) or [])
    return tree, errors


def _unpack_semantic_result(result: Any) -> tuple[Any, Any, list[str]]:
    if isinstance(result, tuple) and len(result) == 3:
        annotated_tree, symtab, errors = result
        return annotated_tree, symtab, list(errors or [])
    annotated_tree = getattr(
        result,
        "annotated_tree",
        getattr(result, "tree", getattr(result, "parse_tree", None)),
    )
    symtab = getattr(result, "symtab", getattr(result, "symbol_table", None))
    errors = list(getattr(result, "errors", getattr(result, "semantic_errors", [])) or [])
    return annotated_tree, symtab, errors


def _format_plain_tree(tree: Any) -> str:
    if tree is None:
        return "(none)"
    try:
        format_tree = _load_format_tree()
        return format_tree(tree, annotated=False)
    except ImportError:
        if hasattr(tree, "format"):
            return tree.format()
        return str(tree)


def _format_annotated_tree(tree: Any) -> str:
    if tree is None:
        return "(none)"
    try:
        format_tree = _load_format_tree()
        return format_tree(tree, annotated=True)
    except ImportError:
        if hasattr(tree, "format"):
            return tree.format(annotated=True)
        return str(tree)


def _format_symtab(symtab: Any) -> str:
    if symtab is None:
        return "(none)"
    if hasattr(symtab, "format_dump"):
        return symtab.format_dump()
    return str(symtab)


def _run_lex(tokens: list[Token], lex_errors: list[str]) -> tuple[str, int]:
    sections: list[str] = []
    token_lines = [t.format() for t in tokens if t.type is not TokenType.EOF]
    sections.append("=== Tokens ===\n" + ("\n".join(token_lines) if token_lines else "(none)"))
    sections.append("=== Lexical Errors ===\n" + ("\n".join(lex_errors) if lex_errors else "(none)"))

    if lex_errors:
        sections.append(f"=== Result ===\nLexical analysis failed with {len(lex_errors)} error(s).")
        return "\n\n".join(sections), 1

    sections.append("=== Result ===\nLexical analysis completed successfully with no errors.")
    return "\n\n".join(sections), 0


def run_compiler(source: str, phase: str = "lex") -> tuple[str, int]:
    """Run the Mini Java compiler up to the requested phase."""
    tokens, lex_errors = tokenize(source)

    if phase == "lex":
        return _run_lex(tokens, lex_errors)

    try:
        parser_mod = _load_parser()
    except ImportError:
        return (
            "Phase 'parse' is not available yet: compiler/parser.py is missing.",
            2,
        )

    parse_fn = getattr(parser_mod, "parse", None)
    if not callable(parse_fn):
        return (
            "Phase 'parse' is not available yet: compiler.parser.parse() is not defined.",
            2,
        )

    tree, syntax_errors = _unpack_parse_result(parse_fn(tokens))

    if phase == "parse":
        sections: list[str] = []
        if lex_errors:
            sections.append("=== Lexical Errors ===\n" + "\n".join(lex_errors))
        if syntax_errors:
            sections.append("=== Syntax Errors ===\n" + "\n".join(syntax_errors))
            if tree is not None:
                sections.append("=== Parse Tree ===\n" + _format_plain_tree(tree))
            total = len(lex_errors) + len(syntax_errors)
            sections.append(f"=== Result ===\nSyntax analysis failed with {total} error(s).")
            return "\n\n".join(sections), 1

        sections.append("=== Parse Tree ===\n" + _format_plain_tree(tree))
        if lex_errors:
            sections.append(
                f"=== Result ===\nSyntax analysis finished with {len(lex_errors)} lexical error(s)."
            )
            return "\n\n".join(sections), 1

        sections.append("=== Result ===\nSyntax analysis completed successfully with no errors.")
        return "\n\n".join(sections), 0

    # phase == "semantic"
    if syntax_errors:
        sections = []
        if lex_errors:
            sections.append("=== Lexical Errors ===\n" + "\n".join(lex_errors))
        sections.append("=== Syntax Errors ===\n" + "\n".join(syntax_errors))
        sections.append(
            "=== Result ===\nSemantic analysis skipped due to syntax error(s)."
        )
        return "\n\n".join(sections), 1

    try:
        semantic_mod = _load_semantic()
    except ImportError:
        return (
            "Phase 'semantic' is not available yet: compiler/semantic.py is missing.",
            2,
        )

    analyze_fn = getattr(semantic_mod, "analyze", None)
    if not callable(analyze_fn):
        return (
            "Phase 'semantic' is not available yet: compiler.semantic.analyze() is not defined.",
            2,
        )

    annotated_tree, symtab, semantic_errors = _unpack_semantic_result(analyze_fn(tree))

    sections = []
    if lex_errors:
        sections.append("=== Lexical Errors ===\n" + "\n".join(lex_errors))
    sections.append("=== Symbol Table Dump ===\n" + _format_symtab(symtab))
    sections.append("=== Annotated Parse Tree ===\n" + _format_annotated_tree(annotated_tree))
    sections.append(
        "=== Semantic Errors ===\n"
        + ("\n".join(semantic_errors) if semantic_errors else "(none)")
    )

    if lex_errors or semantic_errors:
        total = len(lex_errors) + len(semantic_errors)
        sections.append(f"=== Result ===\nSemantic analysis failed with {total} error(s).")
        return "\n\n".join(sections), 1

    sections.append("=== Result ===\nSemantic analysis completed successfully with no errors.")
    return "\n\n".join(sections), 0


def main(argv: list[str] | None = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Mini Java Compiler CLI (Phases 1, 2, and 3)"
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