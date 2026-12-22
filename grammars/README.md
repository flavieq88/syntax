# Grammars

All grammars are in BGF, the Grammar Zoo's XML format. Each folder holds one
file per language, with the same file names throughout.

| Folder | What it is |
|---|---|
| `extracted/` | Grammar Zoo's *extracted* tier, unmodified. Never edited. |
| `upstream-fixes/` | Three grammars from the Grammar Zoo's more-mature tiers (C#, Eiffel, Modula-3), substituted for their extracted versions. See [`upstream-fixes/README.md`](upstream-fixes/README.md). |
| `adapted/` | The final corpus, built from the two folders above by `adapt_lexical_grammar`. Do not edit by hand; rebuild with `python3 -m syntax_tools.build`. |

`output/ebnf-extracted/` and `output/ebnf-adapted/` hold the same grammars as
readable EBNF text, printed faithfully from these BGF files.

## From extracted to adapted

The adaptation step (`syntax_tools/grammar/adapt_lexical_grammar.py`) does
three things, in order:

1. **Substitutes the upstream fixes** for the C#, Eiffel and Modula-3 grammars.
2. **Fills in the lexical grammar.** 19 of the 20 extracted grammars reference
   nonterminals they never define: ISO standards (C99, C++98, C#) keep their
   lexical grammar in a separate clause, and grammars extracted from TXL rely
   on the TXL scanner's built-in classes (`id`, `number`, `stringlit`, ...).
   Per the Grammar Zoo's maturity model, adding the missing lexical part is
   what *adapting* an extracted grammar means. Every added rule is sourced,
   not invented (TXL grammars and reference manual, ECMA-334, ECMA-367, the
   ISO C/C++ standards, Ada 2005 RM 2.1); the module docstring gives the
   source for each language. After this step every grammar passes
   `check_bgf_references`.
3. **Corrects two extraction bugs**, described below.

## Known extraction bugs, corrected in `adapted/`

Both bugs are already in the source BGF files (Grammar Zoo's extraction from
each language's specification); `output/ebnf-extracted/` still shows them.

- **Modula-3: the `&` meta-symbol became a terminal.** In the Modula-3
  report's EBNF, `A & B` means "A or B or both". The extraction copied it
  into `VariableDecl`, `Formal`, `Field` and `Method` as a literal `"&"`, so
  `VariableDecl ::= IDList ":" Type "&" ":=" Expr` demanded
  `VAR x : INTEGER & := 0;`. The four rules are rewritten as `(A [B]) | B`,
  e.g. `VariableDecl ::= IDList ((":" Type [":=" Expr]) | (":=" Expr))`. The
  two genuine `"&"` terminals (`Addop`'s text concatenation and `OtherChar`)
  are kept.
- **C#: wrapped rules were split into alternatives.** Where an ECMA-334 rule
  wraps onto a second (or third) line, the extraction made each line a
  separate alternative, so e.g. `class-declaration` could not parse
  `class List<T> where T : IComparable { }`. Seven rules are joined back into
  one sequence: `compilation-unit`, `class-declaration`, `struct-declaration`,
  `interface-declaration`, `delegate-declaration`, `method-header` and
  `interface-method-declaration`. The `compilation-unit` split was the most
  severe: it allowed `using` directives *or* declarations in a file, never
  both. In `interface-method-declaration` the split also dropped an optional
  marker, making `type-parameter-list` mandatory; it is restored as optional,
  as in ECMA-334. All other C# rules with alternatives were checked against
  the specification and are genuine choices.
