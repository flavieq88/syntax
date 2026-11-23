"""Tabulate and plot properties of each language's keywords.

Builds on ``count_keywords.py`` (same keyword sets) and adds, per language:

From the grammar itself (computed):
  * casing of the keywords: lowercase / UPPERCASE / Capitalized / mixed
  * reserved vs contextual split, where the grammar encodes it (C#, Swift, Dart)
  * logical operators written as words (``and``/``or``/``not``, Fortran ``.and.``)
  * literal values spelled as keywords (``true``, ``false``, ``nil``, ``null`` ...)
  * per-block end keywords (``endif``, ``END-IF``, ``end if`` ...)
  * hyphenated keywords, and average keyword length

From general knowledge (not visible in a CFG; see ``KNOWLEDGE`` below):
  * whether the language's keywords are case-insensitive
  * whether the language has reserved words at all (Fortran does not)

Usage::

    python keyword_properties.py [EBNF_DIR] [--out OUT_DIR]
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import count_keywords as ck

# --------------------------------------------------------------------------- knowledge
# Facts about the real languages that a grammar cannot show. Case sensitivity
# lives in the lexer, and so does reservation (outside the three grammars
# that encode it, see RESERVED_SPLIT).
CASE_INSENSITIVE = {
    "Ada 2005", "COBOL", "Delphi 2006", "Eiffel", "Fortran-90", "VB6",
    "PHP",  # keywords and function names only; $variables are case-sensitive
}
NO_RESERVED_WORDS = {"Fortran-90"}

# --------------------------------------------------------------------------- grammar
LOGICAL_WORDS = {"and", "or", "not", "xor", "andalso", "orelse",
                 ".and.", ".or.", ".not.", ".eqv.", ".neqv."}
LITERAL_WORDS = {"true", "false", "nil", "null", "nothing",
                 ".true.", ".false."}


def _rule_alternatives(text: str, rule: str) -> list[str]:
    """Quoted terminals listed on the right-hand side of ``N("rule") ::= ...``."""
    m = re.search(r'^N\("' + re.escape(rule) + r'"\) ::= (.*);$', text, re.M)
    return ck.TERMINAL_RE.findall(m.group(1)) if m else []


def reserved_split(name: str, path: Path, keywords: set[str]) -> tuple[int, int] | None:
    """(reserved, contextual) where the grammar encodes the split, else None."""
    text = path.read_text(encoding="utf-8")
    if name == "Swift":
        reserved = set(_rule_alternatives(text, "keyword")) & keywords
        return len(reserved), len(keywords - reserved)
    if name == "C# 4.0":
        # One `keyword` rule; the first 77 alternatives (abstract .. while) are
        # the reserved words, the rest are contextual.
        alts = [a for a in _rule_alternatives(text, "keyword") if a in keywords]
        cut = alts.index("while") + 1
        return cut, len(keywords) - cut
    if name == "Dart":
        # identifier ::= IDENTIFIER | ABSTRACT | ASSERT | ... : built-in identifiers.
        m = re.search(r'^N\("identifier"\) ::= (.*);$', text, re.M)
        builtin = {n.lower() for n in re.findall(r'N\("([A-Z_]+)"\)', m.group(1))
                   if not n.startswith("IDENTIFIER")}
        contextual = builtin & keywords
        return len(keywords) - len(contextual), len(contextual)
    if name in NO_RESERVED_WORDS:
        return 0, len(keywords)
    return None


def casing(word: str) -> str:
    letters = word.strip(".").replace("_", "").replace("-", "")
    if letters.islower():
        return "lower"
    if letters.isupper():
        return "upper"
    if letters[0].isupper() and letters[1:].islower():
        return "capitalized"
    return "mixed"


def block_closers(path: Path, keywords: set[str]) -> set[str]:
    """Constructs with their own end keyword (`endif`, `END-IF`, `end if` -> 'if')."""
    closers = {w for w in keywords if re.fullmatch(r"(?i)end-?[a-z]+", w)
               and w.lower() not in {"ending", "end-of-page", "endfile"}}
    raw = path.read_text(encoding="utf-8")
    seconds = re.findall(r'"(?i:end)" "([A-Za-z]+)"', ck.NON_TERMINAL_RE.sub("", raw))
    # `"end" N("sub_or_function")` where that rule only lists keywords (VB6).
    for rule in re.findall(r'"(?i:end)" N\("([^"]+)"\)', raw):
        alts = _rule_alternatives(raw, rule)
        if alts and all(a in keywords for a in alts):
            seconds += alts
    for second in seconds:
        if second in keywords and second.lower() not in {"of", "file"}:
            closers.add(f"end {second}")
    # Count constructs, not spellings: Fortran accepts both `endif` and `end if`.
    return {re.sub(r"(?i)^end[- ]?", "", c).lower() for c in closers}


def properties(ebnf_dir: Path) -> list[dict]:
    rows = []
    for path in sorted(ebnf_dir.glob("*.ebnf")):
        name = ck.language_name(path)
        kws = ck.extract_keywords(path)
        lower = {w.lower() for w in kws}
        cases = [casing(w) for w in kws]
        split = reserved_split(name, path, kws)
        closers = block_closers(path, kws)
        rows.append({
            "language": name,
            "keywords": len(kws),
            "case_insensitive": name in CASE_INSENSITIVE,
            "has_reserved_words": name not in NO_RESERVED_WORDS,
            "reserved": split[0] if split else None,
            "contextual": split[1] if split else None,
            "lowercase": cases.count("lower"),
            "uppercase": cases.count("upper"),
            "capitalized": cases.count("capitalized"),
            "mixed_case": cases.count("mixed"),
            "word_logical_ops": sorted(lower & LOGICAL_WORDS),
            "literal_words": sorted(lower & LITERAL_WORDS),
            "block_closers": sorted(closers, key=str.lower),
            "hyphenated": sum("-" in w for w in kws),
            "avg_length": sum(len(w.strip(".")) for w in kws) / len(kws),
        })
    return sorted(rows, key=lambda r: r["keywords"])


# --------------------------------------------------------------------------- plots
PINK_LIGHT = "#f2a7c3"
EMPTY = "#d9d8d4"

MATRIX_COLUMNS = [
    ("Case-insensitive\nkeywords*", lambda r: r["case_insensitive"]),
    ("No reserved\nwords*", lambda r: not r["has_reserved_words"]),
    ("Contextual keywords\nin grammar", lambda r: bool(r["contextual"])),
    ("UPPERCASE\nkeywords", lambda r: r["uppercase"] > r["keywords"] / 2),
    ("Capitalized\nkeywords", lambda r: r["capitalized"] > 0),
    ("Logical ops\nas words", lambda r: bool(r["word_logical_ops"])),
    ("Literals as\nkeywords", lambda r: bool(r["literal_words"])),
    ("Per-block\nend keywords", lambda r: bool(r["block_closers"])),
    ("Hyphenated\nkeywords", lambda r: r["hyphenated"] > 0),
]


def plot_matrix(rows: list[dict], out: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 9), facecolor=ck.SURFACE)
    ax.set_facecolor(ck.SURFACE)
    for i, row in enumerate(rows):
        for j, (_, test) in enumerate(MATRIX_COLUMNS):
            yes = test(row)
            ax.scatter(j, i, s=170 if yes else 60,
                       color=ck.PINK if yes else "none",
                       edgecolors=ck.PINK if yes else EMPTY, linewidths=1.5)
    totals = [sum(test(r) for r in rows) for _, test in MATRIX_COLUMNS]
    ax.set_xticks(range(len(MATRIX_COLUMNS)))
    ax.set_xticklabels([f"{label}\n({t})" for (label, _), t in zip(MATRIX_COLUMNS, totals)],
                       fontsize=8.5, color=ck.INK)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{r['language']}  ({r['keywords']})" for r in rows],
                       fontsize=9.5, color=ck.INK)
    ax.invert_yaxis()
    ax.set_xlim(-0.6, len(MATRIX_COLUMNS) - 0.4)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Keyword properties by language", color=ck.INK, fontsize=13,
                 fontweight="bold", pad=14)
    fig.text(0.5, 0.015,
             "Languages sorted by keyword count (in brackets).  Column totals in brackets.  "
             "* = general knowledge; all other columns are computed from the grammar.",
             ha="center", fontsize=8.5, color=ck.INK_2)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_reserved_split(rows: list[dict], out: Path) -> None:
    import matplotlib.pyplot as plt

    data = sorted((r for r in rows if r["reserved"] is not None), key=lambda r: r["keywords"])
    names = [r["language"] for r in data]
    res = [r["reserved"] for r in data]
    ctx = [r["contextual"] for r in data]

    fig, ax = plt.subplots(figsize=(8, 3.6), facecolor=ck.SURFACE)
    ck._style(ax)
    ax.barh(names, res, color=ck.PINK, height=0.6, label="Reserved",
            edgecolor=ck.SURFACE, linewidth=2)
    ax.barh(names, ctx, left=res, color=PINK_LIGHT, height=0.6, label="Contextual",
            edgecolor=ck.SURFACE, linewidth=2)
    for y, (r, c) in enumerate(zip(res, ctx)):
        if r:
            ax.text(r / 2, y, str(r), ha="center", va="center", color="white", fontsize=9)
        ax.text(r + c / 2, y, str(c), ha="center", va="center", color=ck.INK, fontsize=9)
    ax.xaxis.grid(True, color=ck.GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelcolor=ck.INK)
    ax.set_xlabel("Keywords", color=ck.INK_2)
    ax.legend(frameon=False, loc="lower right", labelcolor=ck.INK)
    ax.set_title("Reserved vs contextual keywords", color=ck.INK, fontsize=13,
                 fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def plot_avg_length(rows: list[dict], out: Path) -> None:
    import matplotlib.pyplot as plt

    data = sorted(rows, key=lambda r: r["avg_length"])
    fig, ax = plt.subplots(figsize=(8, 7), facecolor=ck.SURFACE)
    ck._style(ax)
    bars = ax.barh([r["language"] for r in data], [r["avg_length"] for r in data],
                   color=ck.PINK, height=0.7)
    for bar, r in zip(bars, data):
        ax.text(bar.get_width() + 0.08, bar.get_y() + bar.get_height() / 2,
                f"{r['avg_length']:.1f}", va="center", fontsize=9, color=ck.INK)
    ax.xaxis.grid(True, color=ck.GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", labelcolor=ck.INK)
    ax.set_xlabel("Average keyword length (characters)", color=ck.INK_2)
    ax.set_title("Average keyword length", color=ck.INK, fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ebnf_dir", nargs="?", default="normalized-ebnf-flavie", type=Path)
    parser.add_argument("--out", default="keyword-counts", type=Path)
    args = parser.parse_args()

    rows = properties(args.ebnf_dir)
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "keyword-properties.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (" ".join(v) if isinstance(v, list) else
                                 f"{v:.2f}" if isinstance(v, float) else v)
                             for k, v in r.items()})

    for r in rows:
        split = f"{r['reserved']}/{r['contextual']}" if r["reserved"] is not None else "-"
        print(f"{r['language']:<12} kw={r['keywords']:>3}  ci={'Y' if r['case_insensitive'] else '-'}"
              f"  res/ctx={split:<7} case(l/U/C/m)={r['lowercase']}/{r['uppercase']}/"
              f"{r['capitalized']}/{r['mixed_case']}  logic={r['word_logical_ops']}"
              f"  lit={r['literal_words']}  closers={len(r['block_closers'])}"
              f"  hyph={r['hyphenated']}  len={r['avg_length']:.1f}")

    plot_matrix(rows, args.out / "keyword-properties-matrix.png")
    plot_reserved_split(rows, args.out / "reserved-vs-contextual.png")
    plot_avg_length(rows, args.out / "keyword-length.png")
    print(f"\nWrote results to {args.out}/")


if __name__ == "__main__":
    main()
