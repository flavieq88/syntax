"""Count the keywords in each grammar of a normalized-EBNF directory and plot them.

A keyword is a word-shaped terminal: a letter followed by letters, digits,
``_`` or ``-`` (plus Fortran's dotted ``.and.``-style operators), appearing as a
quoted literal in the grammar. This follows the method described in
``keywords-analysis.md``:

* Nonterminal names ``N("...")``, ``select("label", ...)`` labels and
  ``value("...")`` built-ins are not terminals and are skipped.
* Single-letter terminals are skipped: they come from lexical rules
  (``letter ::= "a" | "b" | ...``, the ``e`` of an exponent, the ``x`` of
  ``0x``), not from the keyword vocabulary.
* A few non-keyword words are removed by hand (``EXCLUDED`` below), and C99's
  ``_Bool``/``_Complex`` are added back since they start with ``_``.

Usage::

    python count_keywords.py [EBNF_DIR] [--out OUT_DIR]

Prints a table of counts, and writes ``keyword-counts.csv`` plus three plots
into OUT_DIR (default ``keyword-counts/``), each as PNG, SVG and PDF (choose
with ``--formats``; SVG and PDF keep the text selectable).
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

# A double-quoted literal, allowing backslash escapes inside.
_LITERAL = r'"((?:[^"\\]|\\.)*)"'
TERMINAL_RE = re.compile(_LITERAL)
# Constructs whose quoted argument is a name, not a terminal.
NON_TERMINAL_RE = re.compile(r'\b(?:N|value)\(' + _LITERAL + r'\)')
SELECT_LABEL_RE = re.compile(r'\bselect\(' + _LITERAL + r'\s*,')
WORD_RE = re.compile(r'^(?:[A-Za-z][A-Za-z0-9_-]+|\.[A-Za-z]+\.)$')

# Display name for each grammar file, keyed by file-name prefix.
LANGUAGE_NAMES = {
    "ada": "Ada",
    "basic": "Visual Basic",
    "c-": "C",
    "cobol": "COBOL",
    "cpp": "C++",
    "csharp": "C#",
    "dart": "Dart",
    "eiffel": "Eiffel",
    "erlang": "Erlang",
    "fortran": "Fortran",
    "haskell": "Haskell",
    "java": "Java",
    "js": "JavaScript",
    "lua": "Lua",
    "modula": "Modula",
    "pascal": "Pascal",
    "php": "PHP",
    "python": "Python",
    "smalltalk": "Smalltalk",
    "swift": "Swift",
}

# Word-shaped terminals that are not keywords, per language prefix.
EXCLUDED = {
    # Attribute names used after a tick: X'Access, T'Range, ...
    "ada": {"Access", "Delta", "Digits", "Range"},
    # Stand-in for a literal double quote character.
    "modula": {"DQUOTE"},
    # HTML tag names in the inline-HTML rules.
    "php": {"body", "form", "head", "html", "script", "table", "td", "tr"},
    # Layout markers and string-prefix spellings.
    "python": {"INDENT", "DEDENT", "ur", "uR", "Ur", "UR"},
}

# Keywords the word pattern misses because they start with "_".
ADDED = {
    "c-": {"_Bool", "_Complex"},
}


def _lookup(table: dict, stem: str, default):
    for prefix, value in table.items():
        if stem.startswith(prefix):
            return value
    return default


def language_name(path: Path) -> str:
    return _lookup(LANGUAGE_NAMES, path.stem, path.stem)


def extract_keywords(path: Path) -> set[str]:
    """Return the set of keywords used by the grammar in ``path``."""
    text = path.read_text(encoding="utf-8")
    text = NON_TERMINAL_RE.sub("", text)
    text = SELECT_LABEL_RE.sub("select(", text)
    words = {t for t in TERMINAL_RE.findall(text) if WORD_RE.match(t)}
    words -= _lookup(EXCLUDED, path.stem, set())
    words |= {w for w in _lookup(ADDED, path.stem, set()) if f'"{w}"' in text}
    return words


def count_all(ebnf_dir: Path) -> dict[str, set[str]]:
    """Map language name -> keyword set, for every .ebnf file in ``ebnf_dir``."""
    return {language_name(p): extract_keywords(p) for p in sorted(ebnf_dir.glob("*.ebnf"))}


# --------------------------------------------------------------------------- plots

INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#fcfcfb"
PINK = "#d6407a"

# Image formats every plot is written in; set from --formats. Each plot is saved
# once per format, with the extension of ``out`` swapped.
FORMATS = ["png", "svg", "pdf"]


def save_figure(fig, out: Path) -> None:
    """Save ``fig`` in every format of FORMATS, keeping text selectable.

    SVG text stays as <text> elements and PDF fonts are embedded as TrueType,
    so labels can be selected and searched (use the PDF with \\includegraphics).
    """
    import matplotlib as mpl
    with mpl.rc_context({"svg.fonttype": "none", "pdf.fonttype": 42}):
        for fmt in FORMATS:
            fig.savefig(out.with_suffix("." + fmt), dpi=150)


def add_formats_argument(parser) -> None:
    parser.add_argument("--formats", nargs="+", default=list(FORMATS),
                        choices=["png", "svg", "pdf"], help="image formats to write")


def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK_2, length=0)


def plot_counts(keywords: dict[str, set[str]], out: Path) -> None:
    import matplotlib.pyplot as plt

    items = sorted(keywords.items(), key=lambda kv: len(kv[1]))
    names = [k for k, _ in items]
    counts = [len(v) for _, v in items]

    fig, ax = plt.subplots(figsize=(8, 7), facecolor=SURFACE)
    _style(ax)
    bars = ax.barh(names, counts, color=PINK, height=0.7)
    for bar, n in zip(bars, counts):
        ax.text(bar.get_width() + 3, bar.get_y() + bar.get_height() / 2, str(n),
                va="center", fontsize=9, color=INK)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Keywords in the grammar", color=INK_2)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.set_xlim(0, max(counts) * 1.08)
    fig.tight_layout()
    save_figure(fig, out)
    plt.close(fig)


def plot_shared_heatmap(keywords: dict[str, set[str]], out: Path) -> None:
    """Pairwise count of keywords two languages share (case-insensitive)."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    order = sorted(keywords, key=lambda k: len(keywords[k]))
    lower = {k: {w.lower() for w in keywords[k]} for k in order}
    n = len(order)
    matrix = [[len(lower[a] & lower[b]) for b in order] for a in order]

    cmap = LinearSegmentedColormap.from_list(
        "pink", ["#fdf0f5", "#f2a7c3", "#d6407a", "#9c1f52", "#5c0f30"])
    # Use a log-ish scale so small overlaps stay visible next to COBOL's 321.
    from matplotlib.colors import SymLogNorm
    norm = SymLogNorm(linthresh=5, vmin=0, vmax=max(max(r) for r in matrix))

    fig, ax = plt.subplots(figsize=(11, 9.5), facecolor=SURFACE)
    im = ax.imshow(matrix, cmap=cmap, norm=norm)
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(order, rotation=60, ha="right", fontsize=9, color=INK)
    ax.set_yticklabels(order, fontsize=9, color=INK)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i in range(n):
        for j in range(n):
            v = matrix[i][j]
            ax.text(j, i, str(v), ha="center", va="center", fontsize=7,
                    color="white" if norm(v) > 0.4 else INK,
                    fontweight="bold" if i == j else "normal")
    cbar = fig.colorbar(im, ax=ax, shrink=0.7)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(colors=INK_2, length=0)
    cbar.set_label("Shared keywords (log scale)", color=INK_2)
    ax.set_title("Keywords shared between languages (case-insensitive)",
                 color=INK, fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_figure(fig, out)
    plt.close(fig)


def plot_most_common(keywords: dict[str, set[str]], out: Path, top: int = 30) -> None:
    """The keywords found in the most languages (case-insensitive)."""
    import matplotlib.pyplot as plt

    counter = Counter(w.lower() for ws in keywords.values() for w in {x.lower() for x in ws})
    common = sorted(counter.most_common(top), key=lambda kv: (kv[1], kv[0]))
    words = [w for w, _ in common]
    counts = [c for _, c in common]

    fig, ax = plt.subplots(figsize=(8, 9), facecolor=SURFACE)
    _style(ax)
    bars = ax.barh(words, counts, color=PINK, height=0.7)
    for bar, c in zip(bars, counts):
        ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2, str(c),
                va="center", fontsize=9, color=INK)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlim(0, len(keywords) + 1)
    ax.set_xticks(range(0, len(keywords) + 1, 5))
    ax.set_xlabel(f"Number of languages (out of {len(keywords)})", color=INK_2)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.set_title("Most common keywords across languages", color=INK,
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_figure(fig, out)
    plt.close(fig)


# --------------------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ebnf_dir", nargs="?", default="normalized-ebnf-flavie", type=Path)
    parser.add_argument("--out", default="keyword-counts", type=Path)
    parser.add_argument("--no-plots", action="store_true")
    add_formats_argument(parser)
    args = parser.parse_args()
    FORMATS[:] = args.formats

    keywords = count_all(args.ebnf_dir)
    if not keywords:
        raise SystemExit(f"no .ebnf files in {args.ebnf_dir}")

    width = max(map(len, keywords))
    for name, words in sorted(keywords.items(), key=lambda kv: len(kv[1])):
        print(f"{name:<{width}}  {len(words):>4}")

    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "keyword-counts.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["language", "keyword_count", "keywords"])
        for name, words in sorted(keywords.items(), key=lambda kv: len(kv[1])):
            writer.writerow([name, len(words), " ".join(sorted(words, key=str.lower))])

    if not args.no_plots:
        plot_counts(keywords, args.out / "keyword-counts.png")
        plot_shared_heatmap(keywords, args.out / "shared-keywords-heatmap.png")
        plot_most_common(keywords, args.out / "most-common-keywords.png")
    print(f"\nWrote results to {args.out}/")


if __name__ == "__main__":
    main()
