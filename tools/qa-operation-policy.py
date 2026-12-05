#!/usr/bin/env python3
"""OSR public-site policy gate: fail if unapproved operating modes drift.

Read-only, stdlib-only and safe for PRs. This checker expresses the CURRENT
approval boundary, not a permanent ban on future approved functionality.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "osr.co.kr"
RECARE = "https://osr-korea.github.io/RECARE/"
FLAGS = {
    "analyticsEnabled": "false",
    "contactEnabled": "false",
    "mfaEnabled": "false",
    "mfaEnrollmentRequired": "false",
    "turnstileSiteKey": "''",
}
CONFIG = re.compile(r"window\.OSR_CMS\s*=\s*Object\.freeze\(\s*\{(?P<body>.*?)\}\s*\)\s*;?", re.S)
FIELD = re.compile(r"\b([A-Za-z]\w*)\s*:\s*(true|false|'[^']*'|\"[^\"]*\")\s*(?=,|$)", re.S)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.fieldsets = []
        self.remote_scripts = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "form" and d.get("id") == "contact-form":
            self.forms.append(d)
        if tag == "fieldset" and d.get("id") == "contact-fields":
            self.fieldsets.append(d)
        if tag == "script" and d.get("src", "").strip().startswith(("http:", "https:", "//")):
            self.remote_scripts.append(d["src"])


def inspect(root: Path):
    failures = []
    checked = []

    def read(name):
        file = root / name
        checked.append(name)
        if not file.is_file():
            failures.append(name + ": required file missing")
            return ""
        return file.read_text(encoding="utf-8")

    config = read("cms/config.js")
    matches = CONFIG.findall(config)
    if len(matches) != 1:
        failures.append("cms/config.js: exactly one frozen configuration required")
        settings = {}
    else:
        pairs = FIELD.findall(matches[0].strip())
        settings = dict(pairs)
        if len(settings) != len(pairs):
            failures.append("cms/config.js: duplicate config fields")
        if len(settings) < len(FLAGS) + 2:
            failures.append("cms/config.js: expected operating fields missing")
    for key, expected in FLAGS.items():
        if settings.get(key) != expected:
            failures.append("cms/config.js: " + key + " requires separate approval to change")
    api = settings.get("url", "").strip("\"'")
    if not re.fullmatch(r"https://[a-z0-9]+\.supabase\.co", api):
        failures.append("cms/config.js: unexpected OSR Supabase hostname")
    browser_key = settings.get("key", "").strip("\"'")
    if not browser_key.startswith("sb_publishable_") or len(browser_key) < 30:
        failures.append("cms/config.js: publishable browser key required; no server credentials")

    cname = read("CNAME").strip()
    if cname != DOMAIN:
        failures.append("CNAME: unexpected official domain")
    robots = read("robots.txt")
    if "Sitemap: https://" + DOMAIN + "/sitemap.xml" not in robots:
        failures.append("robots.txt: sitemap must reference official domain")
    menu_text = read("site-menu.json")
    try:
        menu = json.loads(menu_text)
        if menu.get("external", {}).get("href") != RECARE:
            failures.append("site-menu.json: RE:CARE separate demo entry changed")
    except (ValueError, AttributeError):
        failures.append("site-menu.json: invalid navigation JSON")

    xml = read("sitemap.xml")
    try:
        tree = ET.fromstring(xml)
        namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [x.text for x in tree.findall("s:url/s:loc", namespace)]
        if len(locs) < 25 or len(locs) != len(set(locs)):
            failures.append("sitemap.xml: unexpectedly small or duplicate site index")
        if any(not loc or urlsplit(loc).scheme != "https"
               or urlsplit(loc).hostname != DOMAIN for loc in locs):
            failures.append("sitemap.xml: off-domain or insecure public URL")
    except ET.ParseError:
        failures.append("sitemap.xml: invalid XML")

    contact = read("contact/index.html")
    parser = Tags()
    parser.feed(contact)
    if len(parser.forms) != 1 or "hidden" not in parser.forms[0]:
        failures.append("contact/index.html: unapproved visible web submission form")
    if len(parser.fieldsets) != 1 or "disabled" not in parser.fieldsets[0]:
        failures.append("contact/index.html: unapproved enabled web submission controls")

    privacy = read("privacy/index.html")
    if "운영 전 검토 초안" not in privacy or "현재 집계는 비활성화되어 있습니다" not in privacy:
        failures.append("privacy/index.html: missing draft and inactive analytics disclosure")

    # The public site currently has no cross-domain script tags. New third-party
    # analytics or JavaScript requires a reviewed explicit change to this guard.
    if parser.remote_scripts:
        failures.append("contact/index.html: unapproved external script")
    index = read("index.html")
    front = Tags()
    front.feed(index)
    if front.remote_scripts:
        failures.append("index.html: unapproved external script")

    return {
        "status": "PASS" if not failures else "FAIL",
        "checks": len(checked) + len(FLAGS) + 2,
        "checked_files": checked,
        "findings": failures,
        "scope": "public frontend operating flags, form, notices, official domain, RE:CARE link",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    result = inspect(args.root)
    print("OSR configuration policy: " + result["status"]
          + "; checked files " + str(len(result["checked_files"]))
          + "; findings " + str(len(result["findings"])))
    for finding in result["findings"]:
        print("FLAG " + finding)
    raise SystemExit(0 if result["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
