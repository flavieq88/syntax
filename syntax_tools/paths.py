"""Where everything lives in the repository, in one place.

Paths are absolute (resolved from this file), so every tool works from any
working directory.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GRAMMARS = ROOT / "grammars"
EXTRACTED = GRAMMARS / "extracted"            # input: Grammar Zoo extracted tier, unmodified
UPSTREAM_FIXES = GRAMMARS / "upstream-fixes"  # input: three more-mature Grammar Zoo grammars
ADAPTED = GRAMMARS / "adapted"                # final BGF, built by adapt_lexical_grammar

OUTPUT = ROOT / "output"
EBNF_ADAPTED = OUTPUT / "ebnf-adapted"        # final grammars as canonical EBNF
EBNF_EXTRACTED = OUTPUT / "ebnf-extracted"    # extracted grammars as EBNF (used for keyword counts)
RAILROAD = OUTPUT / "railroad"                # one railroad-diagram page per final grammar (generated, not committed)
FIGURES = OUTPUT / "figures"                  # keyword tables and plots (generated, not committed)
MINING = OUTPUT / "mining"                    # recurring-structure reports (generated, not committed)
