"""Export one rule's railroad diagram from a railroad_bgf.py HTML page to PDF.

The diagram is printed by headless Chrome/Edge, so its labels stay real text
(selectable, searchable, copyable) and the lines stay vector. The PDF page is
sized to the diagram, with no margins.

Usage::

    python -m syntax_tools.grammar.railroad_to_pdf output/railroad/c-c99-iso-9899-tc3.html direct-declarator
    python -m syntax_tools.grammar.railroad_to_pdf PAGE.html RULE -o out.pdf

Works on Windows, Linux and WSL (where it drives the Windows browser).
"""

from __future__ import annotations

import argparse
import html as html_lib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

BROWSER_CANDIDATES = [
    "google-chrome", "chromium", "chromium-browser", "msedge",
    "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe",
    "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for cand in BROWSER_CANDIDATES:
        found = shutil.which(cand) or (cand if os.path.exists(cand) else None)
        if found:
            return found
    sys.exit("No Chrome/Chromium/Edge found; install one or add it to BROWSER_CANDIDATES.")


def extract_svg(page: str, rule: str) -> str:
    start = page.find(f'<section id="{html_lib.escape(rule)}">')
    if start < 0:
        sys.exit(f"Rule {rule!r} not found in the page.")
    s = page.index("<svg", start)
    return page[s:page.index("</svg>", s) + len("</svg>")]


def browser_path(path: Path, browser: str) -> str:
    """Path as the browser sees it (a Windows path when driving a .exe from WSL)."""
    if browser.endswith(".exe") and shutil.which("wslpath"):
        win = subprocess.run(["wslpath", "-w", str(path)], capture_output=True,
                             text=True, check=True).stdout.strip()
        return win
    return str(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("page", type=Path, help="railroad diagram HTML page")
    parser.add_argument("rule", help="rule name, e.g. direct-declarator")
    parser.add_argument("-o", "--out", type=Path, help="output PDF (default: <rule>.pdf next to the page)")
    args = parser.parse_args()

    svg = extract_svg(args.page.read_text(encoding="utf-8"), args.rule)
    # White background instead of the diagram's beige.
    svg = re.sub(r"background-color:[^;]+;", "background-color:white;", svg)
    width = float(re.search(r'\bwidth="([\d.]+)"', svg).group(1))
    height = float(re.search(r'\bheight="([\d.]+)"', svg).group(1))

    out = (args.out or args.page.with_name(f"{args.page.stem}-{args.rule}.pdf")).resolve()
    # The browser fails silently when it can't overwrite the PDF (e.g. it is
    # open in a viewer on Windows), so remove it first to surface that error.
    try:
        out.unlink(missing_ok=True)
    except PermissionError:
        sys.exit(f"Can't overwrite {out}: close it in your PDF viewer and run again.")
    tmp = out.with_suffix(".tmp.html")
    tmp.write_text(
        "<!doctype html><meta charset='utf-8'><style>"
        f"@page {{ size: {width}px {height}px; margin: 0 }}"
        "html, body { margin: 0; padding: 0; background: white } svg { display: block }"
        f"</style>{svg}",
        encoding="utf-8",
    )
    browser = find_browser()
    try:
        subprocess.run(
            [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={browser_path(out, browser)}",
             browser_path(tmp, browser)],
            check=True, capture_output=True, timeout=120,
        )
    finally:
        tmp.unlink(missing_ok=True)
    if not out.exists():
        sys.exit(f"The browser did not write {out}.")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
