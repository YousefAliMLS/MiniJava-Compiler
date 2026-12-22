# Mini Java Compiler - Phase 2 Technical Report: Syntax Analyzer

**Course:** CSCI415 - Compiler Design (Fall 2026)  
**Team:** Team 9  
**Deliverable:** Phase 2 Report (Syntax Analysis / Parser)  
**Implementation:** Python (Standard Library Only, No External Parser Libraries)

### Team 9 Members
- **Member 1:** Hamza Taher Essam (ID: 231001880) - Lexer Consolidation & Pipeline Integration (`compiler/lexer.py`, `main.py`)
- **Member 2:** Mostafa Abd Elhamied Ismael (ID: 231000842) - Parse Tree & Structural Parser (`compiler/parse_tree.py`, `compiler/parser.py`)
- **Member 3:** Yousef Mahmoud Ali (ID: 231001086) - Team Leader, Test Suites, and Reports (`tests/phase2_tests.txt`, `docs/phase2_report.pdf`)
- **Member 4:** Yosef Mohamed Yacoup (ID: 231000016) - Expression Grammar & Parser Tests (`compiler/parser.py`, `tests/test_parser.py`)
- **Member 5:** Youssef Hassan Nasr (ID: 231000751) - Lexer & Error Recovery Verification (`tests/test_lexer.py`, `tests/test_parser.py`)

---

## 1. Formal Grammar (EBNF)

The parser consumes the token stream produced by Phase 1 (`compiler/lexer.py`) and recognizes the following non-left-recursive Mini Java grammar:

```ebnf
Program        := ClassDecl+
ClassDecl      := CLASS IDENTIFIER LCUR MemberList RCUR
MemberList     := Member*
Member         := FieldDecl | MethodDecl
FieldDecl      := Modifiers Type IDENTIFIER (ASSIGN Expression)? SEMICOLON
MethodDecl     := Modifiers ReturnType MethodName LPAR ParamList RPAR Block
Modifiers      := (PUBLIC | STATIC)*
ReturnType     := VOID | Type
MethodName     := IDENTIFIER | MAIN
Type           := (INT | FLOAT | BOOLEAN_TYPE | CHAR | STRING_TYPE | IDENTIFIER) (LSQU RSQU)?
ParamList      := (Type IDENTIFIER (COMMA Type IDENTIFIER)*)?

Block          := LCUR StmtList RCUR
StmtList       := Statement*
Statement      := Block | IfStmt | WhileStmt | ForStmt
                | ReturnStmt SEMICOLON | VarDecl SEMICOLON
                | AssignStmt SEMICOLON | ExprStmt SEMICOLON | SEMICOLON
VarDecl        := Type IDENTIFIER (ASSIGN Expression)?
AssignStmt     := IDENTIFIER (LSQU Expression RSQU)? ASSIGN Expression
ExprStmt       := Expression
ReturnStmt     := RETURN Expression?
IfStmt         := IF LPAR Expression RPAR Statement (ELSE Statement)?
WhileStmt      := WHILE LPAR Expression RPAR Statement
ForStmt        := FOR LPAR ForInit SEMICOLON Expression SEMICOLON ForUpdate RPAR Statement
ForInit        := VarDecl | AssignStmt | epsilon
ForUpdate      := AssignStmt | ExprStmt | epsilon

Expression     := LogicalOr
LogicalOr      := LogicalAnd ('||' LogicalAnd)*
LogicalAnd     := Equality ('&&' Equality)*
Equality       := Relational (('==' | '!=') Relational)*
Relational     := Additive (('<' | '<=' | '>' | '>=') Additive)*
Additive       := Multiplicative (('+' | '-') Multiplicative)*
Multiplicative := Unary (('*' | '/' | '%') Unary)*
Unary          := ('!' | '+' | '-') Unary | Postfix
Postfix        := Primary ('[' Expression ']' | '(' ArgList ')' | '.' IDENTIFIER)*
Primary        := IDENTIFIER | NUMBER | STRING | BOOLEAN | '(' Expression ')'
ArgList        := (Expression (',' Expression)*)?
```

**Ambiguity Resolution:**
- **Dangling-else:** `IfStmt` checks for an optional `ELSE` immediately after parsing the `then` statement, so every `else` binds to the nearest unmatched `if`.
- **Left Recursion:** All binary operator rules use iteration (`while` loops in `_binary_level()`) rather than left-recursive calls.
- **Operator Precedence (lowest to highest):** `||` < `&&` < `==, !=` < `<, <=, >, >=` < `+, -` < `*, /, %` < unary `!, +, -` < postfix `[], (), .` < primary literals/parentheses. All binary operators are left-associative.
- **LL(k) Lookahead:** `_is_method_ahead()` distinguishes methods from fields by peeking past modifiers, type, and name for `(`, while `_is_var_decl_ahead()` and `_is_assign_stmt_ahead()` disambiguate variable declarations, assignments, and expression statements.

---

## 2. Parsing Technique and Justification

We implemented a hand-crafted **Recursive Descent Parser** (`compiler/parser.py`).

- **Direct Mapping:** Each grammar non-terminal maps cleanly to one Python method (`parse_class_decl`, `parse_if_stmt`, `parse_additive`, etc.), making the code easy to read, debug, and explain.
- **Zero External Libraries:** Uses only Python standard library features, complying strictly with course rules.
- **Natural Tree Construction:** Each method returns a `ParseNode` representing its grammar rule and attaches child nodes directly during parsing.
- **Simple Precedence Handling:** Layered expression methods enforce precedence and associativity with minimal code via a shared `_binary_level()` helper.

---

## 3. Parse Tree Structure

The Parse Tree is defined in `compiler/parse_tree.py` using the `ParseNode` dataclass:

- `label: str` - Grammar rule name for non-terminals (e.g., `Program`, `ClassDecl`, `IfStmt`) or token type name for leaves.
- `token: Token | None` - Attached `Token(type, lexeme, line, column)` for terminal leaves (`None` for non-terminals).
- `children: list[ParseNode]` - Ordered child nodes representing the derivation.
- `data_type: str | None` and `symbol: Any` - Optional annotation fields reserved for Phase 3 semantic analysis.

`format_tree(node, annotated=False)` prints the tree with two-space indentation per depth level:

```text
Program
  ClassDecl
    CLASS: 'class' (line 1, col 1)
    IDENTIFIER: 'Student' (line 1, col 7)
    ...
      IfStmt
        IF: 'if' (line 4, col 9)
        ...
```

---

## 4. Syntax Error Detection and Recovery

- **Detection:** `_expect(token_type, expected_desc)` verifies each required token. On mismatch, `_error()` records a message containing the expected construct, exact 1-based line and column, and the actual token found:
  - `Syntax Error: Expected ';' at line 38, column 9, but found 'int'.`
  - `Syntax Error: Expected boolean condition expression at line 39, column 13, but found ')'.`
- **Lexical Error Resilience:** Phase 1 lexical errors are reported before parsing, and the parser consumes the valid token stream (ending in `EOF`) without crashing.
- **Panic-Mode Recovery:** When `_expect()` or an expression rule fails, it raises an internal `ParseAbort` exception caught at the nearest statement, field, method, or class boundary. `_synchronize()` skips tokens until a safe synchronization point (`;`, `}`, `{`, or a starter keyword such as `class`, `public`, `static`, `void`, `if`, `while`, `for`, `return`, or a type keyword) and resumes parsing so multiple syntax errors are reported in a single run.
