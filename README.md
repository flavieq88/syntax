# Survey of programming language syntax

This repository compares the syntax of 20 programming languages through their grammars from the [Grammar Zoo](https://slebok.github.io/zoo/): Ada, C, C++, C#, COBOL, Dart, Eiffel, Erlang, Fortran, Haskell, Java, JavaScript, Lua, Modula, Pascal, PHP, Python, Smalltalk, Swift and Visual Basic.

It contains the grammars, a Python package for processing them, and the
generated EBNF.

## Project
This research project was done during the Fall 2026 semester at McGill University, under the guidance of Prof. Christophe Dubach in the Compilation and Architecture Synthesis Lab.

The goal of the project was to conduct a survey of general-purpose programming languages, to identify any patterns or differences in syntactic constructs and understand the design choices behind these decisions, within the historical and human context.

## Setup

At least Python 3.10 is required. To setup the project dependencies, run:

```bash
pip install -r requirements.txt
```

## Repository layout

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

The following commands can be run from the repository root.

```bash
python3 -m syntax_tools.build                                  # grammars/adapted and both EBNF folders
python3 -m syntax_tools.build --railroad --figures --mining    # also diagrams, keyword figures, mining report
python3 -m unittest discover -v                                # tests
```
