# Survey of programming language syntax

This repository compares the syntax of 20 programming languages through their
grammars from the [Grammar Zoo](https://slebok.github.io/zoo/): Ada, C, C++,
C#, COBOL, Dart, Eiffel, Erlang, Fortran, Haskell, Java, JavaScript, Lua,
Modula-3, Delphi (Pascal), PHP, Python, Smalltalk, Swift and Visual Basic.
It contains the grammars, a Python package for processing them, and the
generated EBNF.

## Setup

Python 3.10 or later. Most tools use only the standard library; railroad
diagrams need `railroad-diagrams` and the keyword figures need `matplotlib`:

```bash
pip install -r requirements.txt
```

## Layout

```text
grammars/                the grammars, as BGF (XML)            -> grammars/README.md
  extracted/             input: Grammar Zoo's extracted tier, unmodified
  upstream-fixes/        input: 3 grammars from Grammar Zoo's more-mature tiers
  adapted/               final: lexical gaps filled in, extraction bugs fixed
output/
  ebnf-adapted/          final grammars as readable EBNF text
  ebnf-extracted/        extracted grammars as EBNF (keyword counts use these)
  railroad/ figures/ mining/   generated on demand, not committed
syntax_tools/            Python package
  grammar/               parse, normalize, adapt, check, draw     -> syntax_tools/grammar/README.md
  analysis/              production shapes, mining, keywords      -> syntax_tools/analysis/README.md
  paths.py               every folder location, in one place
  build.py               rebuilds the generated files in order
tests/
```

## Quick start

Run every command from the repository root.

```bash
python3 -m syntax_tools.build                                  # grammars/adapted and both EBNF folders
python3 -m syntax_tools.build --railroad --figures --mining    # also diagrams, keyword figures, mining report
python3 -m unittest discover -v                                # tests
```

Every tool also runs on its own as `python3 -m syntax_tools.<subpackage>.<module>`;
see the READMEs linked above for each one's options.
