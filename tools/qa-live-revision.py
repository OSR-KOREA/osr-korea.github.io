#!/usr/bin/env python3
"""Confirm deployed HTML equals checked-out GitHub Pages source (not stale CDN bytes)."""
from __future__ import annotations

import hashlib
from pathlib import Path
import time
import urllib.error
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://osr.co.kr"
HEADERS = {"User-Agent": "OSR-Deployment-Revision-QA/1.0", "Accept-Encoding": "identity"}


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=12) as res:
        if res.status != 200:
            raise AssertionError(f"HTTP {res.status}: {url}")
        if urllib.parse.urlsplit(res.geturl()).hostname != "osr.co.kr":
            raise AssertionError(f"Unexpected destination: {url} -> {res.geturl()}")
        return res.read(2_000_001)


def expected_pages():
    xml = ET.fromstring((ROOT / "sitemap.xml").read_bytes())
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    urls = [x.text for x in xml.findall("s:url/s:loc", ns)]
    if len(urls) < 25:
        raise AssertionError("Source sitemap incomplete")
    pages = []
    for url in urls:
        if not url or not url.startswith(BASE + "/"):
            raise AssertionError(f"Unexpected sitemap domain: {url}")
        relative = urllib.parse.urlsplit(url).path.lstrip("/")
        pages.append((url, ROOT / relative / "index.html"))
    pages.append((BASE + "/404.html", ROOT / "404.html"))
    # Search and dynamic post pages intentionally stay outside the SEO sitemap,
    # but their public HTML and scripts still must match the deployed revision.
    known={url for url, _ in pages}
    for relative in ("search/index.html","post/index.html","safety/index.html","portal/search.js","portal/post.js",
                     "assets/inner-bundle.css","assets/library-tail-bundle.css","events/events-data.js","events/activity-records.json","events/activity-register.js","events/activity-register.css","cms/public.js","partners/network.css","members/expert-profile.css"):
        endpoint=relative.removesuffix("index.html") if relative.endswith("index.html") else relative
        url=BASE+"/"+endpoint
        if url not in known:
            pages.append((url,ROOT/relative))
    # Include highest-risk public styles and hero imagery in deployment parity.
    # The critical stylesheet is inlined in HTML but also committed as a
    # reproducible build asset; it must match the deployed artifact.
    for relative in (
        "assets/home-bundle.css",
        "assets/home-critical.css",
        "assets/photos/geumgang-sejonbong.webp",
        "assets/photos/geumgang-sejonbong-960.webp",
        "assets/photos/geumgang-sejonbong-1280.webp",
        "assets/field-photos.css",
        "assets/activity-action-charts.css",
        "assets/photos/summit-yarigatake.webp",
        "assets/photos/disaster-classroom.webp",
        "assets/photos/instructor-seminar.webp",
    ):
        url = BASE + "/" + relative
        if url not in {page_url for page_url, _ in pages}:
            pages.append((url, ROOT / relative))
    return pages


def compare(pages):
    mismatches = []
    for url, file in pages:
        if not file.is_file():
            raise AssertionError(f"Missing checked-out source: {file}")
        try:
            deployed = fetch(url)
            if len(deployed) > 2_000_000:
                raise AssertionError(f"Deployed public asset unexpectedly large: {url}")
        except (OSError, AssertionError, urllib.error.URLError) as exc:
            mismatches.append(f"{url} ({type(exc).__name__}: {exc})")
            continue
        source = file.read_bytes()
        if hashlib.sha256(deployed).digest() != hashlib.sha256(source).digest():
            mismatches.append(url)
    return mismatches


def main():
    pages = expected_pages()
    deadline = time.monotonic() + 180
    attempt = 0
    while True:
        attempt += 1
        mismatches = compare(pages)
        if not mismatches:
            print(f"PASS {len(pages)} deployed public HTML, search/detail JS and interior CSS assets byte-identical to checked-out revision", flush=True)
            return
        print(f"Waiting for GitHub Pages deployment (check {attempt}): "
              f"{len(mismatches)}/{len(pages)} files not yet matching; "
              + ", ".join(mismatches[:3]), flush=True)
        if time.monotonic() >= deadline:
            raise AssertionError(
                f"Live site did not converge to checked-out public assets after {attempt} checks. "
                f"Different/missing pages: {len(mismatches)}. Examples: {mismatches[:5]}"
            )
        time.sleep(12)


if __name__ == "__main__":
    main()
