# `syntax_tools.grammar`

Tools that read, transform and draw BGF grammars. Run each from the
repository root as `python3 -m syntax_tools.grammar.<module>`. Only top-level
`*.bgf` files in an input directory are processed.

| Module | Purpose |
|---|---|
| `bgf_parser` | Typed BGF AST, XML parser, and canonical pretty-printer |
| `normalize_bgf` | Convert every BGF file in a directory to `.ebnf` text |
| `adapt_lexical_grammar` | Build `grammars/adapted/` (see [`grammars/README.md`](../../grammars/README.md)) |
| `check_bgf_references` | Report nonterminals that are used but never defined |
| `railroad_bgf` | One railroad-diagram HTML page per grammar |
| `railroad_to_pdf` | Export one rule's railroad diagram to a PDF |

## `bgf_parser`

Reads BGF XML into an immutable typed AST. XML namespace prefixes and
formatting are normalized; unknown constructs or malformed BGF raise
`BGFParseError` rather than being silently discarded.

```python
from syntax_tools.grammar.bgf_parser import parse, format_grammar

grammar = parse("grammars/adapted/c-c99-iso-9899-tc3.bgf")
print(grammar.roots, grammar.productions[0])
print(format_grammar(grammar))
```

`parse_string()` parses a document already in memory. The top-level nodes are
`Grammar(roots, productions, namespace)` and
`Production(nonterminal, expression, label)`. Expression nodes:

| AST node | BGF element | Meaning |
|---|---|---|
| `Terminal` | `terminal` | Exact terminal text |
| `Nonterminal` | `nonterminal` | Nonterminal reference |
| `Sequence` | `sequence` | Ordered concatenation |
| `Choice` | `choice` | Alternatives |
| `Optional` | `optional` | Zero or one |
| `ZeroOrMore` / `OneOrMore` | `star` / `plus` | Repetition |
| `SeparatedZeroOrMore` / `SeparatedOneOrMore` | `sepliststar` / `seplistplus` | List with an explicit separator |
| `Epsilon` / `Empty` | `epsilon` / `empty` | Empty string / empty language |
| `Any` / `Not` | `any` / `not` | Arbitrary symbol / negation |
| `Selectable` / `Marked` | `selectable` / `marked` | Named or marked annotation |
| `Value` | `value` | Built-in value category |

`format_expression`, `format_production` and `format_grammar` print the
canonical EBNF-like notation, which keeps every AST distinction:

```text
N("Expr")   "if"   (N("Expr") "+" N("Expr"))   [N("Expr")]   (N("Expr"))*
sep*(N("Item"), ",")   select("condition", N("Expr"))   epsilon   empty
```

`select(...)` keeps BGF selector metadata; it does not change the language.

## `normalize_bgf`

```bash
python3 -m syntax_tools.grammar.normalize_bgf INPUT_DIRECTORY OUTPUT_DIRECTORY
```

Each `name.bgf` becomes `name.ebnf`.

## `adapt_lexical_grammar`

```bash
python3 -m syntax_tools.grammar.adapt_lexical_grammar [INPUT_DIRECTORY OUTPUT_DIRECTORY]
```

Defaults to `grammars/extracted/` → `grammars/adapted/`. What it adds and
fixes, and why, is in [`grammars/README.md`](../../grammars/README.md); the
module docstring lists the source of every added rule.

## `check_bgf_references`

```bash
python3 -m syntax_tools.grammar.check_bgf_references INPUT_DIRECTORY
```

Checks that every referenced nonterminal has a production in the same grammar
and that every declared root exists. Prints `OK`/`FAIL` per grammar and one
line per undefined name, and exits non-zero on any problem. The extracted
grammars fail by design (missing lexical rules); `grammars/adapted/` passes
20/20.

## `railroad_bgf`

```bash
python3 -m syntax_tools.grammar.railroad_bgf INPUT_DIRECTORY OUTPUT_DIRECTORY
```

Renders each production with the `railroad-diagrams` package, one
self-contained HTML page per grammar, with a table of contents and root
productions marked. `python3 -m syntax_tools.build --railroad` writes them to
`output/railroad/`.

## `railroad_to_pdf`

```bash
python3 -m syntax_tools.grammar.railroad_to_pdf PAGE.html RULE [-o OUT.pdf]
```

Prints one rule's diagram from a `railroad_bgf` page to a PDF sized to the
diagram, with a white background and selectable text. Uses a headless
Chrome, Chromium or Edge (on WSL, the Windows one). Stops with an error if
the target PDF is open in a viewer and cannot be overwritten.
