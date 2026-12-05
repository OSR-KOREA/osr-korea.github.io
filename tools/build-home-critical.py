"""Derive a first-viewport CSS subset from the exact homepage bundle.

This is an additive build artifact; it does not change production HTML.
Run --fix to regenerate assets/home-critical.css, otherwise verify freshness.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import soupsieve
import tinycss2
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "assets/home-bundle.css"
TARGET = ROOT / "assets/home-critical.css"
HOME = ROOT / "index.html"
ROOT_SELECTORS = (
    ".osr-skip, .osr-site-header, #main > .hero, "
    "#main > .strip, #main > .home-menu, #main > .home-feature"
)
DYNAMIC = re.compile(
    r":(?:focus-visible|focus-within|hover|focus|active|visited|target|checked|disabled|enabled)\b",
    re.I,
)
PSEUDO_ELEMENT = re.compile(r"(?:::|:)(?:before|after|first-letter|first-line|marker|selection)(?:\([^()]*\))?", re.I)
BROAD = re.compile(r"^(?:\*|:root|html|body)(?:\s|[,:.#\[]|$)", re.I)


def build():
    soup = BeautifulSoup(HOME.read_text(encoding="utf-8"), "html.parser")
    critical_roots = soup.select(ROOT_SELECTORS)
    if len(critical_roots) < 4:
        raise RuntimeError("Critical homepage DOM roots missing")
    root_ids = {id(node) for node in critical_roots}
    cache = {}

    def applies(selector):
        if selector in cache:
            return cache[selector]
        query = PSEUDO_ELEMENT.sub("", DYNAMIC.sub("", selector))
        if not query.strip():
            cache[selector] = False
            return False
        if BROAD.match(query.strip()):
            cache[selector] = True
            return True
        try:
            matches = soup.select(query)
        except Exception:
            # Unknown selectors are not silently selected. Failing closed catches
            # selectors unsupported by SoupSieve before they can cause FOUC.
            raise RuntimeError(f"Unsupported CSS selector in critical CSS generator: {selector}")
        result = False
        for el in matches:
            if any(id(ancestor) in root_ids for ancestor in (el, *el.parents)):
                result = True
                break
        cache[selector] = result
        return result

    counted = [0, 0]

    def select_rules(rules):
        selected = []
        for rule in rules:
            if rule.type == "qualified-rule":
                selector = tinycss2.serialize(rule.prelude).strip()
                if applies(selector):
                    selected.append(tinycss2.serialize([rule]))
                    counted[0] += 1
                else:
                    counted[1] += 1
            elif rule.type == "at-rule" and rule.content is not None:
                # Preserve original media/supports group ordering and nesting.
                children = select_rules(tinycss2.parse_rule_list(
                    rule.content, skip_comments=True, skip_whitespace=True
                ))
                if children:
                    selected.append("@" + rule.lower_at_keyword +
                                    tinycss2.serialize(rule.prelude) + "{" +
                                    "".join(children) + "}")
            elif rule.type == "at-rule" and rule.content is None:
                # No @import/@charset or font declarations in the source bundle.
                raise RuntimeError(f"Unexpected bare at-rule: {rule.lower_at_keyword}")
        return selected

    css = BUNDLE.read_text(encoding="utf-8")
    if re.search(r"@import\b|@charset\b|url\s*\(", css, re.I):
        raise RuntimeError("Cannot inline CSS with imports or relative URLs")
    rules = tinycss2.parse_rule_list(css, skip_comments=True, skip_whitespace=True)
    selected = select_rules(rules)
    if counted[0] < 35 or not selected:
        raise RuntimeError(f"Suspiciously small critical CSS selection: {counted}")
    output = "/* Generated from home-bundle.css: above-fold header, hero and navigation. */\n" + "\n".join(selected) + "\n"
    print(f"Critical rules selected {counted[0]}; excluded {counted[1]}; size {len(output.encode('utf-8'))} / {len(css.encode('utf-8'))} bytes")
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fix", action="store_true")
    args = parser.parse_args()
    output = build()
    if args.fix:
        TARGET.write_text(output, encoding="utf-8")
    elif TARGET.read_text(encoding="utf-8") != output:
        raise SystemExit("Stale critical CSS; run python tools/build-home-critical.py --fix")
    print("Critical stylesheet is in sync with the six source stylesheets")


if __name__ == "__main__":
    main()
