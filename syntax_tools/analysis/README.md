# `syntax_tools.analysis`

Analyses over a corpus of grammars. Run each from the repository root as
`python3 -m syntax_tools.analysis.<module>`.

| Module | Purpose |
|---|---|
| `bgf_analysis` | Normalize and count complete production shapes |
| `analyze_bgf` | One production-shape report per grammar |
| `bgf_mining` | Mine recurring subtrees and structural patterns |
| `mine_bgf` | Corpus-wide mining report in JSON |
| `render_analysis_html` | Interactive HTML view of the mining report |
| `count_keywords` | Keyword count per language; tables and plots |
| `keyword_properties` | Keyword properties: case, reserved vs contextual, block closers, ... |
| `keyword_concepts` | Keywords and keyword concepts shared between languages |

## Production shapes: `bgf_analysis`, `analyze_bgf`

`production_shape(expression)` normalizes a complete right-hand side: every
nonterminal becomes `N`, selectors and labels are dropped, and terminals and
all other structure are kept. So `N("Target") "=" N("Source")` and
`N("Name") "=" N("Value")` share the shape `sequence(N, "=", N)`.
`analyze_production_shapes(grammar)` counts the shapes in a grammar.

```bash
python3 -m syntax_tools.analysis.analyze_bgf INPUT_DIRECTORY OUTPUT_DIRECTORY
```

Each `name.bgf` produces `name.shapes.txt`: the number of productions, the
number of distinct shapes, and each shape with its frequency.

## Recurring structures: `bgf_mining`, `mine_bgf`, `render_analysis_html`

Mining looks at every AST subtree, not only whole right-hand sides, and
collects two kinds of record:

- **Recurring subtrees:** exact normalized fragments such as
  `sequence("(", N, ")")` or `sepliststar(N, ",")`.
- **Structural patterns:** positional relations, recorded with the actual
  terminals: `sequence(T1, subtree, T2)`, `separated-repetition(subtree, T)`,
  `sequence(repetition(subtree), T)`, `sequence(T, N)`, `sequence(N, T)` and
  `sequence(N, T, N)`.

Every record carries its `frequency`, the languages and productions it occurs
in (production ids are `grammar-stem:index:LHS#label`), its terminals, a few
example productions, and the larger recurring structures that contain it.
Terminals are classed mechanically as `keyword` (identifier-shaped) or
`punctuation` (everything else); this is not a claim about any lexer.

```bash
python3 -m syntax_tools.analysis.mine_bgf INPUT_DIRECTORY OUTPUT_JSON [--minimum-frequency 2] [--examples 5]
python3 -m syntax_tools.analysis.render_analysis_html INPUT_JSON OUTPUT_HTML
```

The HTML page is self-contained. It has search, frequency and language-count
filters, relation and terminal filters, sorting, expandable provenance, and
links from each containing shape to its own record. By default it hides
records with no terminals; choose **Any terminal content** to show them.
`python3 -m syntax_tools.build --mining` writes both files to `output/mining/`.

## Keywords: `count_keywords`, `keyword_properties`, `keyword_concepts`

A keyword is a quoted terminal shaped like a word (a letter, then letters,
digits, `_` or `-`; plus Fortran's dotted `.and.`-style operators).
Nonterminal names, selector labels and single letters are skipped, a few
non-keywords are excluded by hand (Ada attribute names, Python's
`INDENT`/`DEDENT` and `ur`-style string prefixes, PHP's HTML tag names, Modula-3's `DQUOTE`), and C99's
`_Bool`/`_Complex` are added back. `count_keywords.py`'s docstring has the
details.

`count_keywords` and `keyword_properties` read `output/ebnf-extracted/` by
default: the adapted grammars' added lexical rules contain word-shaped
terminals (integer suffixes like `UL`, ASCII names like `ACK`) that are not
keywords. `keyword_concepts` reads `output/ebnf-adapted/`.

```bash
python3 -m syntax_tools.analysis.count_keywords      [EBNF_DIR] [--out DIR] [--no-plots] [--formats png svg pdf]
python3 -m syntax_tools.analysis.keyword_properties  [EBNF_DIR] [--out DIR] [--formats ...]
python3 -m syntax_tools.analysis.keyword_concepts    [EBNF_DIR] [--out DIR] [--formats ...]
                                                     [--min-langs 10] [--top 40] [--titles]
```

All three write CSV tables and plots to `output/figures/` (or `--out`). PDF and
SVG keep the text selectable. In `keyword_concepts`, `--min-langs` is how many
languages a concept must appear in to get a row, `--top` is the number of
exact keywords plotted, and `--titles` adds a title above each figure.
`keyword_properties` takes two properties from general knowledge rather than
the grammar (a grammar cannot show them): which languages' keywords are
case-insensitive, and that Fortran has no reserved words.
`python3 -m syntax_tools.build --figures` runs all three.
