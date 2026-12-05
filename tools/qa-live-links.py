#!/usr/bin/env python3
"""Check public same-origin links/assets as deployed. No private API or login requests."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://osr.co.kr"
HEADERS = {"User-Agent": "OSR-Public-Link-QA/1.0", "Accept": "*/*"}
BLOCKED_PREFIXES = ("/cms/", "/api/", "/auth/", "/rest/", "/storage/", "/admin/")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.targets.append(("link", attrs["href"]))
        if tag in ("script", "img", "source") and attrs.get("src"):
            self.targets.append(("resource", attrs["src"]))
        if tag == "link" and attrs.get("rel", "") in ("stylesheet", "icon") and attrs.get("href"):
            self.targets.append(("resource", attrs["href"]))
        if tag in ("img", "source") and attrs.get("srcset"):
            for item in attrs["srcset"].split(","):
                url = item.strip().split()
                if url:
                    self.targets.append(("resource", url[0]))


def request(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers=HEADERS)
    try:
        response = urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.geturl(), (response.read(1_500_001) if method == "GET" else b"")


def canonical_target(page, raw):
    raw = raw.strip()
    if not raw or raw.startswith("#") or raw.startswith(("data:", "mailto:", "tel:", "javascript:", "blob:")):
        return None
    parsed = urllib.parse.urlsplit(urllib.parse.urljoin(BASE + page, raw))
    if parsed.hostname != "osr.co.kr":
        return None
    if parsed.scheme != "https":
        raise AssertionError(f"Non-HTTPS same-origin link in {page}: {raw}")
    if parsed.path.startswith(BLOCKED_PREFIXES):
        return None
    return urllib.parse.urlunsplit(("https", "osr.co.kr", parsed.path or "/", parsed.query, ""))


def probe(url):
    errors = []
    for attempt in range(2):
        try:
            code, final, _ = request(url, "HEAD")
            parsed = urllib.parse.urlsplit(final)
            if code != 200 or parsed.scheme != "https" or parsed.hostname != "osr.co.kr":
                raise AssertionError(f"HTTP {code}, redirected to {final}")
            return url, None
        except (OSError, AssertionError, urllib.error.URLError) as exc:
            errors.append(str(exc))
            if attempt == 0:
                time.sleep(0.4)
    return url, errors[-1]


def main():
    status, final, data = request(BASE + "/sitemap.xml")
    if status != 200 or len(data) > 1_500_000:
        raise AssertionError("Live sitemap cannot be read safely")
    root = ET.fromstring(data)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sitemap = [x.text for x in root.findall("s:url/s:loc", ns)]
    if len(sitemap) < 25:
        raise AssertionError("Public sitemap missing entries")
    # Functional public routes may intentionally be excluded from SEO indexing.
    functional=[url for url in (BASE+"/search/",BASE+"/post/") if url not in sitemap]
    targets = {}
    for page_url in sitemap+functional:
        page = urllib.parse.urlsplit(page_url).path or "/"
        status, final, body = request(page_url)
        if status != 200 or urllib.parse.urlsplit(final).hostname != "osr.co.kr":
            raise AssertionError(f"Live public page unavailable: {page_url}")
        parser = Links()
        parser.feed(body.decode("utf-8", errors="replace"))
        for kind, raw in parser.targets:
            target = canonical_target(page, raw)
            if target is None:
                continue
            targets.setdefault(target, []).append((page, kind))
    # Avoid repeatedly fetching repeated site-wide headers/footers.
    print(f"Public sitemap pages: {len(sitemap)}, functional routes: {len(functional)}; unique internal links and assets: {len(targets)}", flush=True)
    errors = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(probe, url) for url in targets]
        for future in as_completed(futures):
            url, error = future.result()
            if error:
                sources = ", ".join(sorted(set(p for p, _ in targets[url]))[:4])
                errors.append((url, error, sources))
    for url, error, sources in sorted(errors):
        print(f"FAIL {url} from {sources}: {error}", flush=True)
    if errors:
        raise AssertionError(f"{len(errors)} deployed internal links/assets failed out of {len(targets)}")
    print(f"PASS deployed internal links and assets {len(targets)}/{len(targets)} across {len(sitemap)+len(functional)} public pages", flush=True)


if __name__ == "__main__":
    main()
