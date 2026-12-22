"""Rebuild everything generated in the repository, in dependency order.

    grammars/extracted + grammars/upstream-fixes
        -> grammars/adapted          (adapt_lexical_grammar)
        -> output/ebnf-adapted       (normalize_bgf, final grammars)
        -> output/ebnf-extracted     (normalize_bgf, extracted grammars; keyword counts use these)
        -> output/railroad           (railroad_bgf, with --railroad)
        -> output/figures            (keyword scripts, with --figures)
        -> output/mining             (recurring-structure report, with --mining)

Usage::

    python -m syntax_tools.build [--railroad] [--figures] [--mining]
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from syntax_tools import paths


def run(module: str, *args) -> None:
    print(f"$ python -m {module} {' '.join(map(str, args))}", flush=True)
    subprocess.run([sys.executable, "-m", module, *map(str, args)], check=True, cwd=paths.ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--railroad", action="store_true", help="also regenerate the railroad-diagram pages")
    parser.add_argument("--figures", action="store_true", help="also regenerate the keyword tables and plots")
    parser.add_argument("--mining", action="store_true", help="also regenerate the recurring-structure report")
    args = parser.parse_args()

    run("syntax_tools.grammar.adapt_lexical_grammar", paths.EXTRACTED, paths.ADAPTED)
    run("syntax_tools.grammar.check_bgf_references", paths.ADAPTED)
    run("syntax_tools.grammar.normalize_bgf", paths.ADAPTED, paths.EBNF_ADAPTED)
    run("syntax_tools.grammar.normalize_bgf", paths.EXTRACTED, paths.EBNF_EXTRACTED)

    if args.railroad:
        run("syntax_tools.grammar.railroad_bgf", paths.ADAPTED, paths.RAILROAD)

    if args.figures:
        run("syntax_tools.analysis.count_keywords")
        run("syntax_tools.analysis.keyword_properties")
        run("syntax_tools.analysis.keyword_concepts")

    if args.mining:
        paths.MINING.mkdir(parents=True, exist_ok=True)
        report = paths.MINING / "recurring-structures.json"
        run("syntax_tools.analysis.mine_bgf", paths.ADAPTED, report, "--minimum-frequency", 2, "--examples", 5)
        run("syntax_tools.analysis.render_analysis_html", report, report.with_suffix(".html"))


if __name__ == "__main__":
    main()
