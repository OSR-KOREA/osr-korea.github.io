"""Audit visible footer release labels across sitemap routes."""
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlparse
import re
root=Path(__file__).resolve().parent.parent
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
routes=[urlparse(x.text).path for x in ET.parse(root/"sitemap.xml").findall("s:url/s:loc",ns)]+["/404.html"]
for route in dict.fromkeys(routes):
    p=root/"404.html" if route=="/404.html" else root/route.strip("/")/"index.html"
    source=p.read_text(encoding="utf-8")
    footers=re.findall(r"<footer\b[^>]*>.*?</footer>",source,re.S|re.I)
    versions=[v for footer in footers for v in re.findall(r"\bV\d+\.\d+\.\d+\b",footer)]
    print(route,",".join(versions) or "no explicit release label")
    if any(v!="V1.8.0" for v in versions):
        print("STALE RELEASE LABEL",route)
