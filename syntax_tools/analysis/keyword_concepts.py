"""Which keywords (and which keyword *concepts*) do the languages share?

Builds on ``count_keywords.py``: it extracts the keyword set of every grammar
in a normalized-EBNF directory, then looks at sharing in two ways.

* **Exact** — the same spelling, case-insensitive (``if`` in C and ``IF`` in
  Modula-3 count as one keyword).
* **Concept** — different spellings of the same idea grouped together, e.g.
  ``def`` / ``fun`` / ``func`` / ``function`` / ``procedure`` / ``sub`` all
  count as *define a function*. The mapping is hand-written (``CONCEPTS``
  below); a few words mean different things in different languages, and
  ``OVERRIDES`` fixes those per language (Ada's ``is`` is not a type test,
  Eiffel's ``require`` is a precondition, not an import, ...).

The adapted grammars (the default input) also contain lexical rules, which
add word-shaped terminals that are not keywords: integer-literal suffixes
(``UL``, ``ll``, ...), Haskell's ASCII control-character names (``NUL``,
``ESC``, ...) and COBOL's ``CR``/``DB`` picture symbols. Those are dropped.

Usage::

    python -m syntax_tools.analysis.keyword_concepts [EBNF_DIR] [--out OUT_DIR] [--top N]
                               [--min-langs N] [--formats png svg pdf]

Each plot is written once per format (default: png, svg and pdf). The SVG
and PDF keep text as text, so it stays selectable and searchable; use the
PDF with LaTeX's \includegraphics.

Writes into OUT_DIR (default ``output/figures/``):

* ``shared-exact-keywords.png``  — top N exact keywords: which languages use
  them (matrix) and in how many (bars).
* ``shared-keyword-concepts.png`` — every concept: the spelling each
  language uses (matrix) and in how many languages (bars).
* ``shared-keyword-concepts-by-family.png`` — the same, with languages
  grouped by family (``FAMILIES``) instead of ordered by keyword count.
* ``keyword-concepts.csv`` — concept x language table of spellings.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from syntax_tools import paths

from syntax_tools.analysis import count_keywords as ck

# --------------------------------------------------------------------------- filtering

LEXICAL_NOISE = re.compile(r"^[uUlL]{1,3}$")  # integer-literal suffixes
HASKELL_ASCII = {
    "NUL", "SOH", "STX", "ETX", "EOT", "ENQ", "ACK", "BEL", "BS", "HT", "LF",
    "VT", "FF", "CR", "SO", "SI", "DLE", "DC1", "DC2", "DC3", "DC4", "NAK",
    "SYN", "ETB", "CAN", "EM", "SUB", "ESC", "FS", "GS", "RS", "US", "SP", "DEL",
}
EXTRA_EXCLUDED = {"Haskell": HASKELL_ASCII, "COBOL": {"CR", "DB"}}


def load_keywords(ebnf_dir: Path) -> dict[str, set[str]]:
    """Language -> lower-cased keyword set, with lexical noise removed."""
    out = {}
    for lang, words in ck.count_all(ebnf_dir).items():
        drop = EXTRA_EXCLUDED.get(lang, set())
        out[lang] = {w.lower() for w in words
                     if w not in drop and not LEXICAL_NOISE.match(w)}
    return out


# --------------------------------------------------------------------------- concepts

# Concept -> spellings (lower case). A spelling may only belong to one concept;
# per-language exceptions go in OVERRIDES.
CONCEPTS: dict[str, list[str]] = {
    # control flow
    "if": ["if"],
    "else": ["else"],
    "then": ["then"],
    "else-if": ["elif", "elsif", "elseif"],
    "multi-way branch": ["switch", "case", "inspect", "evaluate", "selectcase"],
    "default branch": ["default", "others", "otherwise"],
    "while loop": ["while"],
    "for loop": ["for", "foreach"],
    "repeat/until loop": ["repeat", "until"],
    "plain loop": ["loop", "perform"],
    "do (loop/block)": ["do"],
    "break / exit loop": ["break", "exit"],
    "continue / next iteration": ["continue", "cycle"],
    "goto": ["goto", "go"],
    "return": ["return"],
    "block begin": ["begin"],
    "block end": ["end"],
    # exceptions
    "throw / raise": ["throw", "raise"],
    "try": ["try"],
    "catch / handler": ["catch", "except", "exception", "rescue"],
    "finally": ["finally"],
    # definitions
    "function definition": ["function", "def", "func", "procedure", "subroutine", "sub"],
    "anonymous function": ["lambda", "fun", "agent"],
    "class": ["class"],
    "interface / protocol": ["interface", "protocol"],
    "inheritance": ["extends", "inherit", "inherits", "inherited"],
    "implements": ["implements"],
    "struct / record": ["struct", "record"],
    "enum": ["enum"],
    "union": ["union"],
    "type definition": ["typedef", "typealias", "type", "newtype", "subtype"],
    "variable declaration": ["var", "let", "local", "dim"],
    "constant": ["const", "constant"],
    "module / package": ["module", "package", "namespace", "library", "unit", "program"],
    "import": ["import", "use", "uses", "using", "include", "require"],
    "generic / template": ["template", "generic"],
    "operator overloading": ["operator"],
    "property get/set": ["get", "set", "property"],
    # objects
    "self reference": ["this", "self", "me", "current"],
    "superclass reference": ["super", "base"],
    "object creation": ["new", "create"],
    "static member": ["static", "shared"],
    "public": ["public"],
    "private": ["private"],
    "protected": ["protected"],
    "abstract": ["abstract", "deferred"],
    "override": ["override", "redefine", "overriding"],
    "virtual": ["virtual"],
    "final / sealed": ["final", "sealed", "frozen"],
    "external / foreign": ["extern", "external", "native"],
    # values and operators
    "true": ["true", ".true."],
    "false": ["false", ".false."],
    "null / nil": ["null", "nil", "nothing"],
    "logical and": ["and", "andalso", ".and."],
    "logical or": ["or", "orelse", ".or."],
    "logical not": ["not", ".not."],
    "xor": ["xor"],
    "modulo / remainder": ["mod", "rem"],
    "integer division": ["div"],
    "type test": ["instanceof", "is"],
    "type query": ["typeof", "typeid", "dynamictype"],
    "sizeof": ["sizeof"],
    "assert": ["assert", "check"],
    "yield": ["yield"],
    "print": ["print", "echo", "display"],
    "deallocate / unbind": ["delete", "del", "deallocate", "unset", "erase"],
    "synchronization": ["synchronized", "lock"],
    "void type": ["void"],
    # built-in types
    "integer type": ["int", "integer", "long", "short"],
    "float type": ["float", "double", "real", "single"],
    "boolean type": ["bool", "boolean", "logical"],
    "char type": ["char", "character", "wchar_t"],
    "string type": ["string"],
}

# Per-language fixes: spelling -> concept, or None to say "not this concept".
OVERRIDES: dict[str, dict[str, str | None]] = {
    "Ada": {"is": None, "until": None,          # `procedure P is`, `delay until`
            "use": "import", "with": "import"},  # `with Pkg; use Pkg;`
    "COBOL": {"display": "print", "perform": "plain loop", "continue": None,
              "end": None, "evaluate": "multi-way branch", "go": "goto",
              "set": None, "is": None, "string": None, "program": None,
              # COBOL words that look like other languages' keywords but are not
              "inspect": None,       # string scanning
              "synchronized": None,  # data alignment clause
              "class": None,         # class condition (character class test)
              "procedure": None,     # PROCEDURE DIVISION
              "record": None, "delete": None, "return": None, "exit": None,
              "for": None, "use": None, "using": None, "exception": None,
              "character": None, "external": None, "native": None},
    "Eiffel": {"require": None, "check": "assert", "current": "self reference",
               "create": "object creation", "local": "variable declaration",
               "until": "repeat/until loop"},
    "Erlang": {"fun": "anonymous function", "rem": "modulo / remainder",
               "catch": "catch / handler"},
    "Fortran": {"continue": None, "exit": "break / exit loop", "type": "struct / record",
                "include": "import", "use": "import"},
    "Haskell": {"type": "type definition", "let": "variable declaration",
                "default": None},  # numeric-defaulting declaration
    "Modula": {"set": None, "exception": None, "except": "catch / handler",
               "exit": "break / exit loop"},
    "PHP": {"exit": None, "select": None, "print": "print", "unset": "deallocate / unbind",
            "real": "float type"},
    "Pascal": {"set": None, "unit": "module / package", "program": "module / package",
               "is": "type test", "except": "catch / handler",
               "default": None},  # property default value
    "Python": {"is": None, "print": "print"},
    "Swift": {"type": None, "set": "property get/set", "is": "type test"},
    "Visual Basic": {"set": None, "let": None, "select": "multi-way branch", "sub": "function definition",
                     "local": None, "is": None, "erase": "deallocate / unbind",
                     "rem": None, "exit": "break / exit loop", "shared": "static member",
                     "static": "static member", "me": "self reference", "nothing": "null / nil",
                     "base": None, "type": "struct / record", "lock": None,
                     "begin": None},  # form-description blocks
    "C#": {"base": "superclass reference", "lock": "synchronization", "select": None,
           "from": None, "let": None, "module": None},  # LINQ / attribute targets
    "Lua": {"local": "variable declaration", "until": "repeat/until loop"},
    "Dart": {"is": "type test", "library": "module / package"},
}

SPELLING_TO_CONCEPT = {s: c for c, spellings in CONCEPTS.items() for s in spellings}
assert len(SPELLING_TO_CONCEPT) == sum(map(len, CONCEPTS.values())), "spelling in two concepts"


def concept_table(keywords: dict[str, set[str]]) -> dict[str, dict[str, list[str]]]:
    """concept -> language -> spellings that language uses for it."""
    table: dict[str, dict[str, list[str]]] = {c: {} for c in CONCEPTS}
    for lang, words in keywords.items():
        fixes = OVERRIDES.get(lang, {})
        for w in sorted(words):
            concept = fixes[w] if w in fixes else SPELLING_TO_CONCEPT.get(w)
            if concept:
                table[concept].setdefault(lang, []).append(w)
    return table


# --------------------------------------------------------------------------- plots

# Output formats for every plot; set from --formats. Each plot is saved once per
# format, with the extension swapped.
FORMATS = ["png"]


def _save(fig, out: Path) -> None:
    import matplotlib as mpl
    # Keep text as real text: selectable <text> in SVG, embedded TrueType in PDF.
    with mpl.rc_context({"svg.fonttype": "none", "pdf.fonttype": 42}):
        for fmt in FORMATS:
            fig.savefig(out.with_suffix("." + fmt), dpi=150, facecolor=ck.SURFACE)

def _language_order(keywords):
    return sorted(keywords, key=lambda k: (len(keywords[k]), k))


# Language families, in plot order. Within a family, languages go by keyword count.
FAMILIES = [
    ("C family", ["C", "C++", "Java", "C#", "JavaScript", "Dart", "PHP", "Swift"]),
    ("Algol / Pascal", ["Pascal", "Modula", "Ada", "Eiffel"]),
    ("Early / English-like", ["Fortran", "COBOL", "Visual Basic"]),
    ("Scripting", ["Python", "Lua"]),
    ("Functional", ["Haskell", "Erlang"]),
    ("Pure OO", ["Smalltalk"]),
]


def _family_order(keywords):
    """(column order, [(family name, size)]) for the languages present."""
    cols, groups, seen = [], [], set()
    for name, members in FAMILIES:
        present = sorted((m for m in members if m in keywords), key=lambda k: (len(keywords[k]), k))
        if present:
            cols += present
            groups.append((name, len(present)))
            seen.update(present)
    rest = [k for k in _language_order(keywords) if k not in seen]
    if rest:
        cols += rest
        groups.append(("Other", len(rest)))
    return cols, groups


# Layout of the matrix figures, in inches.
CELL_W = 0.38    # one language column
CELL_H = 0.27    # one row
BAR_W = 0.9      # the "languages (of N)" bar panel
BAR_GAP = 0.08   # between the grid and the bars
RIGHT_W = 0.3    # room for the bar values
CELL_FONT = 7.0  # largest font inside a cell, in points
# Titles are off by default: in a paper the caption names the figure.
SHOW_TITLES = False


def _text_width(text: str, size: float = 1.0) -> float:
    """Rendered width of one line of text in points, in matplotlib's default font."""
    from matplotlib.textpath import TextPath
    return TextPath((0, 0), text, size=size).get_extents().width


def _fit_size(text: str) -> float:
    """Largest font size (pt) up to CELL_FONT at which ``text`` fits one cell."""
    lines = text.split("\n")
    avail_w = CELL_W * 0.92 * 72 - 3       # cell box is 0.92 of the column
    avail_h = CELL_H * 0.84 * 72 - 1       # and 0.84 of the row
    by_width = avail_w / max(_text_width(line) for line in lines)
    by_height = avail_h / (1.05 * len(lines))
    return min(CELL_FONT, by_width, by_height)


def _matrix_with_bars(rows, cols, cell_text, counts, title, out, row_label_size=8.5,
                      groups=None):
    """Rows x languages grid (filled cell = present, text inside) + count bars.

    ``groups`` is an optional list of (label, size) splitting ``cols`` into
    consecutive families; they are drawn with a gap and labelled underneath.
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    n_rows, n_cols = len(rows), len(cols)
    gap = 0.6
    xs, x = [], 0.0
    for g, (_, size) in enumerate(groups or [("", n_cols)]):
        if g:
            x += gap
        xs += [x + k for k in range(size)]
        x += size
    width = xs[-1] + 1

    # Every part has a fixed size in inches, so the figure is only as wide as
    # its columns need. A narrow figure is scaled down less when it is fitted
    # to a page, so its text comes out larger in print.
    grid_w = width * CELL_W
    top_in = 0.85 + (0.4 if SHOW_TITLES else 0)   # rotated language names (+ title)
    bottom_in = 0.9 if groups else 0.55
    label_w = max(_text_width(r, row_label_size) for r in rows) / 72 + 0.15
    fig_w = label_w + grid_w + BAR_GAP + BAR_W + RIGHT_W
    fig_h = top_in + n_rows * CELL_H + bottom_in
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor=ck.SURFACE)
    gs = fig.add_gridspec(1, 2, width_ratios=[grid_w, BAR_W],
                          wspace=BAR_GAP / ((grid_w + BAR_W) / 2),
                          left=label_w / fig_w, right=1 - RIGHT_W / fig_w,
                          top=1 - top_in / fig_h, bottom=bottom_in / fig_h)
    ax = fig.add_subplot(gs[0])
    bx = fig.add_subplot(gs[1], sharey=ax)

    ax.set_facecolor(ck.SURFACE)
    for i, r in enumerate(rows):
        for j, c in zip(xs, cols):
            text = cell_text(r, c)
            filled = text is not None
            ax.add_patch(FancyBboxPatch(
                (j - 0.46, i - 0.42), 0.92, 0.84, boxstyle="round,pad=0,rounding_size=0.12",
                facecolor=ck.PINK if filled else "#f1f0ed", edgecolor="none"))
            if filled and text:
                if len(text) > 7:
                    text = text.replace("/", "/\n")
                ax.text(j, i, text, ha="center", va="center", fontsize=_fit_size(text),
                        color="white", linespacing=0.9)
    ax.set_xlim(-0.5, width - 0.5)
    ax.set_ylim(n_rows - 0.5, -0.5)
    ax.set_xticks(xs)
    ax.xaxis.tick_top()
    ax.set_xticklabels(cols, rotation=55, ha="left", fontsize=8.5, color=ck.INK)
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels(rows, fontsize=row_label_size, color=ck.INK)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    if groups:
        start = 0
        for label, size in groups:
            x0, x1 = xs[start] - 0.42, xs[start + size - 1] + 0.42
            y = n_rows - 0.5 + 0.25
            ax.plot([x0, x0, x1, x1], [y, y + 0.15, y + 0.15, y], color=ck.INK_2,
                    linewidth=0.9, clip_on=False)
            ax.text((x0 + x1) / 2, y + 0.4, label, ha="center", va="top",
                    fontsize=9, color=ck.INK, fontweight="bold", clip_on=False)
            start += size

    ck._style(bx)
    bx.barh(range(n_rows), counts, color=ck.PINK, height=0.62)
    for i, v in enumerate(counts):
        bx.text(v + 0.4, i, str(v), va="center", fontsize=8, color=ck.INK)
    bx.set_xlim(0, n_cols)
    bx.set_xticks([0, n_cols // 2, n_cols])
    bx.tick_params(axis="x", labelsize=8)
    bx.xaxis.grid(True, color=ck.GRID, linewidth=0.8)
    bx.set_axisbelow(True)
    bx.tick_params(axis="y", left=False, labelleft=False)
    bx.set_xlabel(f"Languages\n(of {n_cols})", color=ck.INK_2, fontsize=8)

    if SHOW_TITLES:
        fig.text(0.5, 1 - 0.3 / fig_h, title, ha="center", fontsize=15,
                 fontweight="bold", color=ck.INK)
    _save(fig, out)
    plt.close(fig)


def plot_exact(keywords, out, top):
    cols = _language_order(keywords)
    counter = Counter(w for ws in keywords.values() for w in ws)
    rows = [w for w, _ in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:top]]
    _matrix_with_bars(
        rows, cols,
        cell_text=lambda w, lang: "" if w in keywords[lang] else None,
        counts=[counter[w] for w in rows],
        title="Most shared keywords",
        out=out, row_label_size=9)


def plot_concepts(keywords, table, out, min_langs, by_family=False):
    cols, groups = _family_order(keywords) if by_family else (_language_order(keywords), None)
    rows = sorted((c for c in table if len(table[c]) >= min_langs),
                  key=lambda c: (-len(table[c]), c))
    _matrix_with_bars(
        rows, cols,
        cell_text=lambda c, lang: "/".join(table[c][lang]) if lang in table[c] else None,
        counts=[len(table[c]) for c in rows],
        title="Shared keyword concepts" + (" by language family" if by_family else ""),
        out=out, groups=groups)


# --------------------------------------------------------------------------- main

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ebnf_dir", nargs="?", default=paths.EBNF_ADAPTED, type=Path)
    parser.add_argument("--out", default=paths.FIGURES, type=Path)
    parser.add_argument("--top", default=40, type=int, help="exact keywords to plot")
    parser.add_argument("--min-langs", default=10, type=int, help="min languages for a concept row")
    parser.add_argument("--formats", nargs="+", default=["png", "svg", "pdf"],
                        choices=["png", "svg", "pdf"], help="image formats to write")
    parser.add_argument("--titles", action="store_true", help="draw a title above each figure")
    args = parser.parse_args()
    global SHOW_TITLES
    SHOW_TITLES = args.titles
    FORMATS[:] = args.formats

    keywords = load_keywords(args.ebnf_dir)
    if not keywords:
        raise SystemExit(f"no .ebnf files in {args.ebnf_dir}")
    table = concept_table(keywords)
    langs = _language_order(keywords)

    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "keyword-concepts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["concept", "languages", *langs])
        for c in sorted(table, key=lambda c: (-len(table[c]), c)):
            w.writerow([c, len(table[c]), *("/".join(table[c].get(l, [])) for l in langs)])

    plot_exact(keywords, args.out / "shared-exact-keywords.png", args.top)
    plot_concepts(keywords, table, args.out / "shared-keyword-concepts.png", args.min_langs)
    plot_concepts(keywords, table, args.out / "shared-keyword-concepts-by-family.png",
                  args.min_langs, by_family=True)

    # Summary: how much does grouping by concept raise sharing?
    exact = Counter(w for ws in keywords.values() for w in ws)
    print(f"{'concept':<28} {'langs':>5}  {'best single spelling':<22}")
    for c in sorted(table, key=lambda c: (-len(table[c]), c))[:25]:
        best = max(CONCEPTS[c], key=lambda s: exact.get(s, 0))
        print(f"{c:<28} {len(table[c]):>5}  {best} ({exact.get(best, 0)})")
    print(f"\nWrote results to {args.out}/")


if __name__ == "__main__":
    main()
