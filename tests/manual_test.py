
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from compiler.lexer import tokenize
from compiler.parser import parse
from compiler.parse_tree import format_tree

# Read your MiniJava source file
source = Path("tests/phase2_tests.txt").read_text(encoding="utf-8")

# PHASE 1: Lexical Analysis
tokens, lex_errors = tokenize(source)

print("\n========== PHASE 1: LEXER ==========")
print("Lexical errors:", lex_errors)

# PHASE 2: Syntax Analysis
tree, syntax_errors = parse(tokens)

print("\n========== PHASE 2: PARSER ==========")

if syntax_errors:
    print("Syntax errors found:")
    for error in syntax_errors:
        print(error)
else:
    print("Syntax Analysis Successful.")

# Display the parse tree
print("\n========== PARSE TREE ==========")
print(format_tree(tree))
