"""Build or verify cascade-safe CSS bundles for inner pages.

No minification, reordering, @import, charset, or relative URL relocation is permitted.
"""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parent.parent
BASE = ("site.css", "site-common.css", "site-final.css", "cms/cms.css", "portal/portal.css")
BUNDLES = {
    "assets/inner-bundle.css": (
        "/* Generated interior CSS bundle; external stylesheet cascade order preserved. */\n",
        BASE,
    ),
    "assets/library-tail-bundle.css": (
        "/* Generated library tail bundle; page-specific inline CSS remains between site.css and this bundle. */\n",
        ("site-common.css", "site-final.css", "portal/portal.css"),
    ),
}
STANDARD_PAGES = ("contact", "search", "post", "faq", "privacy")
STANDARD_LINK = '<link rel="stylesheet" href="/assets/inner-bundle.css?v=20261205b">'
LIBRARY_LINK = '<link rel="stylesheet" href="/assets/library-tail-bundle.css?v=20261205b">'
SOURCE_LINK = '<link rel="stylesheet" href="/site.css?v=1.8.0">'

p = argparse.ArgumentParser()
p.add_argument("--fix", action="store_true", help="Regenerate CSS bundles only, never rewrite page HTML")
args = p.parse_args()

for output, (header, paths) in BUNDLES.items():
    content = header
    for path in paths:
        source = (ROOT / path).read_text(encoding="utf-8")
        if re.search(r"@import\\b|@charset\\b|url\\s*\\(", source, re.I):
            raise SystemExit(f"Recheck CSS URL resolution before bundling: {path}")
        content += "\n/* " + path + " */\n" + source + "\n"
    target = ROOT / output
    if args.fix:
        target.write_text(content, encoding="utf-8")
    elif target.read_text(encoding="utf-8") != content:
        raise SystemExit(f"Stale {output}; run python tools/qa-inner-css.py --fix")

style_tags = re.compile(r'<link\\b[^>]*rel="stylesheet"[^>]*>', re.I)
if not args.fix:
    for name in STANDARD_PAGES:
        source = (ROOT / name / "index.html").read_text(encoding="utf-8")
        links = style_tags.findall(source)
        if links != [STANDARD_LINK]:
            raise SystemExit(f"Unexpected standard stylesheet references on {name}: {links}")
    library = (ROOT / "library/index.html").read_text(encoding="utf-8")
    links = style_tags.findall(library)
    if links != [SOURCE_LINK, LIBRARY_LINK]:
        raise SystemExit(f"Unexpected library stylesheet references: {links}")
    if not (library.index(SOURCE_LINK) < library.index('<style id="osr-v15-pages">') <
            library.index('<style id="osr-book-covers">') < library.index(LIBRARY_LINK)):
        raise SystemExit("Library inline/style source cascade changed")

print("Inner CSS bundles and all six critical page references are consistent")
