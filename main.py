"""Mini Java Compiler CLI Entry Point.

Supports running individual phases (--phase lex | parse | semantic) or all
three phases together (--phase all, or multiple phases via --phases lex parse semantic).
If no source path is passed, falls back to a default Mini Java sample file.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from compiler.lexer import Token, TokenType, tokenize

VALID_PHASES = ("lex", "parse", "semantic")
PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_SAMPLE_CANDIDATES = (
    PROJECT_ROOT / "tests" / "phase3_tests.txt",
    PROJECT_ROOT / "tests" / "phase2_tests.txt",
    PROJECT_ROOT / "Phase 1" / "samples" / "phase1_tests.txt",
)


def _resolve_default_source() -> Path | None:
    for candidate in DEFAULT_SAMPLE_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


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


def _format_lex_section(tokens: list[Token], lex_errors: list[str]) -> tuple[str, int]:
    token_lines = [t.format() for t in tokens if t.type is not TokenType.EOF]
    parts = [
        "=== Tokens ===\n" + ("\n".join(token_lines) if token_lines else "(none)"),
        "=== Lexical Errors ===\n" + ("\n".join(lex_errors) if lex_errors else "(none)"),
    ]
    if lex_errors:
        parts.append(f"=== Phase 1 Result ===\nLexical analysis failed with {len(lex_errors)} error(s).")
        return "\n\n".join(parts), 1
    parts.append("=== Phase 1 Result ===\nLexical analysis completed successfully with no errors.")
    return "\n\n".join(parts), 0


def _run_parse_step(tokens: list[Token]) -> tuple[Any, list[str], str | None, int | None]:
    try:
        parser_mod = _load_parser()
    except ImportError:
        return None, [], "Phase 'parse' is not available yet: compiler/parser.py is missing.", 2

    parse_fn = getattr(parser_mod, "parse", None)
    if not callable(parse_fn):
        return (
            None,
            [],
            "Phase 'parse' is not available yet: compiler.parser.parse() is not defined.",
            2,
        )

    tree, syntax_errors = _unpack_parse_result(parse_fn(tokens))
    return tree, syntax_errors, None, None


def _run_semantic_step(tree: Any) -> tuple[Any, Any, list[str], str | None, int | None]:
    try:
        semantic_mod = _load_semantic()
    except ImportError:
        return (
            None,
            None,
            [],
            "Phase 'semantic' is not available yet: compiler/semantic.py is missing.",
            2,
        )

    analyze_fn = getattr(semantic_mod, "analyze", None)
    if not callable(analyze_fn):
        return (
            None,
            None,
            [],
            "Phase 'semantic' is not available yet: compiler.semantic.analyze() is not defined.",
            2,
        )

    annotated_tree, symtab, semantic_errors = _unpack_semantic_result(analyze_fn(tree))
    return annotated_tree, symtab, semantic_errors, None, None


def run_compiler(
    source: str,
    phase: str = "all",
    phases: list[str] | None = None,
) -> tuple[str, int]:
    """Run the Mini Java compiler for a single phase, 'all', or an explicit list of phases."""
    if phases:
        selected = list(dict.fromkeys(phases))
    elif phase == "all":
        selected = ["lex", "parse", "semantic"]
    else:
        selected = [phase]

    tokens, lex_errors = tokenize(source)
    sections: list[str] = []
    exit_code = 0

    tree: Any = None
    syntax_errors: list[str] = []
    parsed = False

    def ensure_parsed() -> str | None:
        nonlocal tree, syntax_errors, parsed, exit_code
        if parsed:
            return None
        tree, syntax_errors, err_msg, err_code = _run_parse_step(tokens)
        parsed = True
        if err_msg is not None:
            exit_code = err_code if err_code is not None else 2
            return err_msg
        return None

    for current in selected:
        if current == "lex":
            lex_text, lex_code = _format_lex_section(tokens, lex_errors)
            sections.append(lex_text)
            if lex_code != 0:
                exit_code = max(exit_code, lex_code)

        elif current == "parse":
            err_msg = ensure_parsed()
            if err_msg is not None:
                sections.append(err_msg)
                break

            parse_parts: list[str] = []
            if syntax_errors:
                parse_parts.append("=== Syntax Errors ===\n" + "\n".join(syntax_errors))
            parse_parts.append("=== Parse Tree ===\n" + _format_plain_tree(tree))
            total = len(lex_errors) + len(syntax_errors)
            if syntax_errors or lex_errors:
                parse_parts.append(
                    f"=== Phase 2 Result ===\nSyntax analysis completed with {total} error(s)."
                )
                exit_code = max(exit_code, 1)
            else:
                parse_parts.append(
                    "=== Phase 2 Result ===\nSyntax analysis completed successfully with no errors."
                )
            sections.append("\n\n".join(parse_parts))

        elif current == "semantic":
            err_msg = ensure_parsed()
            if err_msg is not None:
                sections.append(err_msg)
                break

            if syntax_errors:
                sections.append(
                    "=== Syntax Errors ===\n"
                    + "\n".join(syntax_errors)
                    + "\n\n=== Phase 3 Result ===\nSemantic analysis skipped due to syntax error(s)."
                )
                exit_code = max(exit_code, 1)
                continue

            annotated_tree, symtab, semantic_errors, sem_err_msg, sem_code = _run_semantic_step(tree)
            if sem_err_msg is not None:
                sections.append(sem_err_msg)
                exit_code = sem_code if sem_code is not None else 2
                break

            sem_parts = [
                "=== Symbol Table Dump ===\n" + _format_symtab(symtab),
                "=== Annotated Parse Tree ===\n" + _format_annotated_tree(annotated_tree),
                "=== Semantic Errors ===\n"
                + ("\n".join(semantic_errors) if semantic_errors else "(none)"),
            ]
            total = len(lex_errors) + len(semantic_errors)
            if semantic_errors or lex_errors:
                sem_parts.append(
                    f"=== Phase 3 Result ===\nSemantic analysis completed with {total} error(s)."
                )
                exit_code = max(exit_code, 1)
            else:
                sem_parts.append(
                    "=== Phase 3 Result ===\nSemantic analysis completed successfully with no errors."
                )
            sections.append("\n\n".join(sem_parts))

    return "\n\n".join(sections), exit_code


def main(argv: list[str] | None = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Mini Java Compiler CLI (Phases 1, 2, and 3)"
    )
    arg_parser.add_argument(
        "source",
        nargs="?",
        help="Path to the Mini Java source file (defaults to the sample test file)",
    )
    arg_parser.add_argument(
        "--phase",
        choices=["lex", "parse", "semantic", "all"],
        default="all",
        help="Run a single phase or all 3 phases in order (default: all)",
    )
    arg_parser.add_argument(
        "--phases",
        nargs="+",
        choices=list(VALID_PHASES),
        metavar="PHASE",
        help="Explicitly pass one or more phases in order, e.g. --phases lex parse semantic",
    )
    args = arg_parser.parse_args(argv)

    path = Path(args.source) if args.source else _resolve_default_source()
    if path is None or not path.is_file():
        target = args.source or "<default sample file>"
        print(f"Error: Source file not found: {target}", file=sys.stderr)
        return 2

    source_code = path.read_text(encoding="utf-8-sig")
    output, code = run_compiler(source_code, phase=args.phase, phases=args.phases)
    print(output)
    return code


if __name__ == "__main__":
    sys.exit(main())