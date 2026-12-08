"""Read-only public activity aggregation and display consistency gate.

Run from repository root: python -m pip install beautifulsoup4==4.13.4
python tools/qa-activity-data.py
"""
from collections import Counter
from copy import deepcopy
from datetime import date
from pathlib import Path
import json
import re
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
PAGES = ("index.html", "events/index.html", "history/index.html",
         "about/index.html", "fields/education/index.html")
FIELDS = {"id", "year", "period", "institution", "title", "people", "theme"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def aggregate(payload):
    require(isinstance(payload, dict), "Invalid activity payload")
    source = date.fromisoformat(payload["sourceDate"])
    require(source.isoformat() == payload["sourceDate"], "Invalid source date")
    topics = payload["themes"]
    require(isinstance(topics, list) and topics, "No topic definitions")
    ids = [t["id"] for t in topics]
    require(len(ids) == len(set(ids)) and all(re.fullmatch(r"[a-z][a-z0-9-]*", x) for x in ids), "Invalid or duplicate topic")
    require(all(isinstance(t["label"], str) and t["label"].strip() for t in topics), "Empty topic label")
    require(isinstance(payload["themeMethod"], str) and payload["themeMethod"].strip(), "Missing classification method")
    records = payload["records"]
    require(isinstance(records, list) and records, "No public records")
    seen = set()
    annual, thematic = {}, {t: {"count": 0, "people": 0, "missing": 0} for t in ids}
    for n, row in enumerate(records, 1):
        require(isinstance(row, dict) and set(row) == FIELDS, f"Record {n}: unexpected schema")
        key, year, people = row["id"], row["year"], row["people"]
        require(type(year) is int and 2000 <= year <= source.year, f"Record {n}: year")
        require(isinstance(key, str) and re.fullmatch(r"20\d{2}-\d+", key) and key.startswith(str(year)+"-") and key not in seen, f"Record {n}: duplicate or invalid ID")
        seen.add(key)
        require(all(isinstance(row[k], str) and row[k].strip() for k in ("period", "institution", "title")), f"Record {n}: empty public field")
        require(isinstance(row["theme"], str) and row["theme"] in thematic, f"Record {n}: unknown theme")
        require(people is None or (type(people) is int and people >= 0), f"Record {n}: invalid people")
        by_year = annual.setdefault(year, {"count": 0, "people": 0, "missing": 0})
        for bucket in (by_year, thematic[row["theme"]]):
            bucket["count"] += 1
            bucket["people"] += 0 if people is None else people
            bucket["missing"] += int(people is None)
    total = {k: sum(v[k] for v in annual.values()) for k in ("count", "people", "missing")}
    require(total == {k: sum(v[k] for v in thematic.values()) for k in total}, "Aggregate mismatch")
    return {"sourceDate": source.isoformat(), "total": total,
            "annual": dict(sorted(annual.items())), "themes": thematic}

def verify_pages(summary, pages):
    total, annual, themes = summary["total"], summary["annual"], summary["themes"]
    years = list(annual)
    latest = years[-1]
    stamp = date.fromisoformat(summary["sourceDate"])
    fmt = lambda n: f"{n:,}"
    errors = []
    def ck(ok, label):
        if not ok:
            errors.append(label)
    for path in PAGES:
        soup = BeautifulSoup(pages[path], "html.parser")
        if path in PAGES[:3]:
            cards = soup.select(".osr-action-metrics > div")
            expected = [
                ("활동기간", f"{len(years)}년 간", f"{years[0]}–{latest}"),
                ("활동건수", f"{fmt(total['count'])}개", "프로그램"),
                ("활동인원", f"{fmt(total['people'])}명", "실적"),
                ("활동주제", f"{fmt(len(themes))}개", "주제"),
            ]
            actual = [(c.span.get_text(strip=True) if c.span else "",
                       c.strong.get_text(strip=True) if c.strong else "",
                       c.small.get_text(strip=True) if c.small else "") for c in cards]
            ck(actual==expected, f"{path}: headline metric labels, values and subtitles")
            for metric in ("people", "count", "theme-people", "theme-count"):
                panels = soup.select(f'[data-series="{metric}"]')
                if len(panels)!=1:
                    errors.append(f"{path}: missing or duplicate series {metric}")
                    continue
                panel=panels[0]
                is_topic=metric.startswith("theme-")
                key=metric.removeprefix("theme-")
                buckets=themes if is_topic else annual
                anchors=panel.select("a.osr-topic-link" if is_topic else "a.osr-action-year")
                field="data-theme" if is_topic else "data-year"
                ck([a.get(field) for a in anchors]==[str(k) for k in buckets], f"{path}: {metric} coverage/order")
                scale=panel.select_one(".osr-action-scale")
                scale_match=re.search(r"0~([\d,]+)", scale.get_text() if scale else "")
                if not scale_match:
                    errors.append(f"{path}: {metric} scale missing")
                    continue
                maximum=int(scale_match.group(1).replace(",",""))
                ck(maximum>0 and maximum>=max(v[key] for v in buckets.values()), f"{path}: {metric} scale")
                if maximum<=0: continue
                if is_topic:
                    ck(panel.get("data-maximum")==str(maximum), f"{path}: {metric} maximum")
                for a in anchors:
                    identifier=a.get(field)
                    bucket=buckets.get(identifier if is_topic else int(identifier) if str(identifier).isdigit() else None)
                    if bucket is None: continue
                    n=bucket[key]
                    number=a.select_one(".osr-topic-number" if is_topic else ".osr-action-number")
                    href=f"/events/?year=all&theme={identifier}#activity-posts" if is_topic else f"/events/?year={identifier}#activity-posts"
                    ratio=re.search(r"--ratio:([\d.]+)%", a.get("style",""))
                    ck(a.get("data-value")==str(n) and number is not None and number.get_text(strip=True)==fmt(n), f"{path}: {metric}/{identifier} value")
                    ck(a.get("href")==href, f"{path}: {metric}/{identifier} link")
                    ck(ratio is not None and abs(float(ratio.group(1))-100*n/maximum)<0.00001, f"{path}: {metric}/{identifier} ratio")
            note=soup.select_one(".osr-action-chart > .osr-action-note")
            note_text=note.get_text() if note else ""
            ck(f"공개 목록 {fmt(total['count'])}개" in note_text and f"{fmt(total['missing'])}개 기록" in note_text, f"{path}: scope note")
            for note in soup.select(".osr-topic-series .osr-action-note"):
                ck(f"인원 미기재 {fmt(total['missing'])}개" in note.get_text(), f"{path}: theme missing-count note")
        if path in ("events/index.html","history/index.html"):
            for year,bucket in annual.items():
                selector=f"#education-{year}" if path.startswith("events/") else f'[data-education-year="{year}"]'
                item=soup.select_one(selector)
                prefix="공개 목록" if path.startswith("events/") else "공개 기록"
                expected=f"{prefix} {fmt(bucket['count'])}개 · {fmt(bucket['people'])}명"
                ck(item is not None and expected in item.get_text(" ",strip=True) and item.select_one(f'a[href="/events/?year={year}#activity-posts"]') is not None, f"{path}: {year} summary/link")
        if path in ("events/index.html","about/index.html","fields/education/index.html"):
            plain=soup.get_text(" ",strip=True)
            ck(f"{fmt(total['count'])}개" in plain, f"{path}: public record count")
            if path!="fields/education/index.html":
                ck(f"{fmt(total['people'])}명" in plain, f"{path}: public people total")
    return errors

def check_repository():
    payload=json.loads((ROOT/"events/activity-records.json").read_text(encoding="utf-8"))
    pages={p:(ROOT/p).read_text(encoding="utf-8") for p in PAGES}
    summary=aggregate(payload)
    errors=verify_pages(summary,pages)
    require(not errors, "Activity consistency gate failed: "+"; ".join(errors))
    # Isolated negative contracts: never write or publish fixture data.
    for mutation in ("duplicate","year","negative","theme","extra","boolean"):
        changed=deepcopy(payload)
        row=changed["records"][0]
        if mutation=="duplicate": changed["records"].append(deepcopy(row))
        elif mutation=="year": row["year"]-=1
        elif mutation=="negative": row["people"]=-1
        elif mutation=="theme": row["theme"]="unknown-qa"
        elif mutation=="extra": row["qa_unapproved_field"]="fixture"
        elif mutation=="boolean": row["people"]=True
        try: aggregate(changed)
        except ValueError: pass
        else: raise ValueError("Negative schema contract accepted: "+mutation)
    for mutation in ("headline","headline_label","headline_subtitle","headline_theme_count","bar","link"):
        changed=dict(pages)
        s=BeautifulSoup(changed["index.html"],"html.parser")
        if mutation=="headline": s.select_one(".osr-action-metrics strong").string="0"
        elif mutation=="headline_label": s.select_one(".osr-action-metrics > div > span").string="QA"
        elif mutation=="headline_subtitle": s.select(".osr-action-metrics small")[2].string="QA"
        elif mutation=="headline_theme_count": s.select(".osr-action-metrics strong")[3].string="110개"
        elif mutation=="bar": s.select_one(".osr-action-year")["data-value"]="-1"
        elif mutation=="link": s.select_one(".osr-action-year")["href"]="/"
        changed["index.html"]=str(s)
        require(bool(verify_pages(summary,changed)), "Negative display contract accepted: "+mutation)
    changed=deepcopy(payload)
    row=deepcopy(changed["records"][0])
    row["id"]=str(row["year"])+"-999999999"
    row["people"]=None
    changed["records"].append(row)
    delta=aggregate(changed)["total"]
    require(delta=={"count":summary["total"]["count"]+1,"people":summary["total"]["people"],"missing":summary["total"]["missing"]+1}, "Null count contract failed")
    require(bool(verify_pages(aggregate(changed),pages)), "Stale display after record insertion not detected")
    return {"status":"PASS","pages":len(PAGES),"contract_tests":13,**summary}

if __name__=="__main__":
    print(json.dumps(check_repository(),ensure_ascii=False,indent=2))
