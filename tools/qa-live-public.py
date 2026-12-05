#!/usr/bin/env python3
"""Read-only public deployment smoke test. Never accesses admin endpoints or user data."""
from __future__ import annotations

import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

BASE = "https://osr.co.kr"
RECARE = "https://osr-korea.github.io/RECARE/"
HEADERS = {"User-Agent": "OSR-Public-Deployment-QA/1.0", "Accept": "*/*"}
CONTEXT = ssl.create_default_context()


class DocumentHead(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = None
        self.og_url = None
        self.robots = None
        self.og_image = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and attrs.get("rel", "").lower() == "canonical":
            self.canonical = attrs.get("href")
        if tag != "meta":
            return
        key = attrs.get("property") or attrs.get("name")
        if key == "og:url":
            self.og_url = attrs.get("content")
        if key == "og:image":
            self.og_image = attrs.get("content")
        if key == "robots":
            self.robots = attrs.get("content")


def fetch(url, accepted=(200,), max_bytes=1_500_000):
    # Transparent retry for transient runner/CDN failures, never bypassing TLS.
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            try:
                resp = urllib.request.urlopen(req, timeout=15, context=CONTEXT)
            except urllib.error.HTTPError as error:
                resp = error
            with resp:
                code = resp.status
                final = resp.geturl()
                parsed = urllib.parse.urlparse(final)
                if parsed.scheme != "https":
                    raise AssertionError(f"HTTPS downgrade: {url} -> {final}")
                if code not in accepted:
                    raise AssertionError(f"Unexpected status {code}: {url}")
                data = resp.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise AssertionError(f"Response too large: {url}")
                return data, final, resp.headers.get("Content-Type", "")
        except (TimeoutError, OSError, AssertionError, urllib.error.URLError) as exc:
            last = exc
            if attempt < 2:
                time.sleep(1 + attempt)
    raise AssertionError(f"Live check failed for {url}: {type(last).__name__}: {last}")


def head(html_bytes):
    document = DocumentHead()
    document.feed(html_bytes.decode("utf-8"))
    return document


def check_page(path):
    expected = BASE + path
    body, final, content_type = fetch(expected)
    if urllib.parse.urlparse(final).hostname != "osr.co.kr":
        raise AssertionError(f"External redirect for public page: {path}: {final}")
    if "text/html" not in content_type:
        raise AssertionError(f"Not an HTML page: {path} {content_type}")
    document = head(body)
    if document.canonical != expected or document.og_url != expected:
        raise AssertionError(f"Canonical/OG mismatch {path}: {document.canonical} / {document.og_url}")
    if not document.og_image or not document.og_image.startswith(BASE + "/assets/"):
        raise AssertionError(f"Bad public social image on {path}")
    if document.robots and "noindex" in document.robots.lower():
        raise AssertionError(f"Published page unexpectedly noindex: {path}")
    print(f"PASS live page {path} canonical + OG + TLS", flush=True)


def main():
    body, final, content_type = fetch(BASE + "/sitemap.xml")
    if "xml" not in content_type:
        raise AssertionError(f"Wrong sitemap content type: {content_type}")
    site = ET.fromstring(body)
    names = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    paths = []
    for node in site.findall("s:url/s:loc", names):
        if not node.text or not node.text.startswith(BASE + "/"):
            raise AssertionError(f"Bad sitemap entry: {node.text}")
        url = node.text
        if url == BASE + "/":
            paths.append("/")
        else:
            paths.append(url[len(BASE):])
    if len(paths) < 25 or len(paths) != len(set(paths)):
        raise AssertionError(f"Missing or duplicated sitemap URLs: {len(paths)}")
    print(f"PASS live HTTPS sitemap {len(paths)} URLs", flush=True)

    robots, _, _ = fetch(BASE + "/robots.txt")
    if f"Sitemap: {BASE}/sitemap.xml".encode() not in robots:
        raise AssertionError("Live robots.txt sitemap mismatch")
    print("PASS live robots.txt", flush=True)

    # Check the full published sitemap, not only handpicked pages.
    for path in paths:
        check_page(path)

    image, image_url, content_type = fetch(BASE + "/assets/osr-share-v152.png", max_bytes=4_000_000)
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) < 1024:
        raise AssertionError("OG share image missing/invalid PNG")
    if urllib.parse.urlparse(image_url).hostname != "osr.co.kr":
        raise AssertionError("OG image redirected away from OSR")
    if "image/png" not in content_type:
        raise AssertionError(f"OG image content type: {content_type}")
    print("PASS live social preview PNG", flush=True)

    error_page, _, _ = fetch(BASE + "/404.html")
    bad = head(error_page)
    if not bad.robots or "noindex" not in bad.robots.lower() or bad.og_url != BASE + "/404.html":
        raise AssertionError("Deployed 404 page metadata mismatch")
    print("PASS deployed 404 page noindex + OG", flush=True)

    # RE:CARE is intentionally hosted separately; verify reachability without sending data.
    _, recare_url, _ = fetch(RECARE)
    if urllib.parse.urlparse(recare_url).hostname not in {"osr-korea.github.io", "osr.co.kr"}:
        raise AssertionError(f"RE:CARE redirected outside an approved domain: {recare_url}")
    print("PASS separately hosted RE:CARE entry page", flush=True)
    print(f"PASS live public domain smoke: {len(paths)} public pages, SEO, image, 404, RE:CARE", flush=True)


if __name__ == "__main__":
    main()
