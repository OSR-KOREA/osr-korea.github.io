#!/usr/bin/env python3
"""Fail only on meaningful Lighthouse laboratory performance regressions.

Three runs for each fixed public route. Uses median measurements to avoid
flaky per-run assertions. This is NOT a CrUX/field-data budget.
"""
from __future__ import annotations
import argparse
import json
import math
import statistics
from pathlib import Path
from urllib.parse import urlparse

PATHS = {
    "/": {"lcp_budget_ms": 2800, "description": "home"},
    "/library/": {"lcp_budget_ms": 2800, "description": "library"},
    "/contact/": {"lcp_budget_ms": 2800, "description": "contact"},
}
MIN_RUNS = 3


class BudgetError(Exception):
    pass


def inspect(folder):
    if not folder.exists():
        raise BudgetError("Lighthouse report folder missing")
    reports = {key: [] for key in PATHS}
    files = sorted(folder.glob("lhr-*.json"))
    if not files:
        raise BudgetError("No Lighthouse report files")
    for file in files:
        try:
            raw = json.loads(file.read_text(encoding="utf-8"))
            address = raw.get("finalUrl", "")
            route = urlparse(address).path
            if route not in PATHS:
                raise BudgetError("Unexpected lighthouse report route")
            if urlparse(address).scheme != "http" or urlparse(address).hostname != "127.0.0.1":
                raise BudgetError("Lighthouse budget must use the isolated local QA server")
            cats = raw["categories"]
            scores = {key: float(cats[key]["score"])
                      for key in ("performance", "accessibility", "best-practices", "seo")}
            numeric = raw["audits"]
            lcp = float(numeric["largest-contentful-paint"]["numericValue"])
            cls = float(numeric["cumulative-layout-shift"]["numericValue"])
            if not (math.isfinite(lcp) and lcp > 0 and math.isfinite(cls) and cls >= 0):
                raise BudgetError("Non-finite or invalid Lighthouse metric")
            if any(not math.isfinite(score) or not 0 <= score <= 1 for score in scores.values()):
                raise BudgetError("Invalid Lighthouse category score")
            reports[route].append({"lcp_ms": lcp, "cls": cls, "scores": scores})
        except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
            raise BudgetError("Malformed Lighthouse report: " + file.name) from exc
    rows = []
    failures = []
    for route, config in PATHS.items():
        group = reports[route]
        if len(group) != MIN_RUNS:
            failures.append(f"{route}: expected {MIN_RUNS} samples, found {len(group)}")
            continue
        lcp = statistics.median(x["lcp_ms"] for x in group)
        cls = statistics.median(x["cls"] for x in group)
        perf = statistics.median(x["scores"]["performance"] for x in group)
        accessibility = min(x["scores"]["accessibility"] for x in group)
        seo = min(x["scores"]["seo"] for x in group)
        best = min(x["scores"]["best-practices"] for x in group)
        issues = []
        if lcp > config["lcp_budget_ms"]:
            issues.append("median LCP over " + str(config["lcp_budget_ms"]) + "ms")
        if cls > 0.1:
            issues.append("median CLS over 0.1")
        if perf < 0.90:
            issues.append("median performance score under 90")
        if accessibility < 0.95:
            issues.append("accessibility score under 95")
        if seo < 0.95:
            issues.append("SEO score under 95")
        if best < 0.90:
            issues.append("best practices score under 90")
        if issues:
            failures.append(route + ": " + ", ".join(issues))
        rows.append({"route": route, "name": config["description"], "runs": len(group),
                     "lcp_median_ms": round(lcp, 1), "lcp_budget_ms": config["lcp_budget_ms"],
                     "cls_median": round(cls, 4), "performance_median": round(perf * 100, 1),
                     "accessibility_min": round(accessibility * 100, 1),
                     "seo_min": round(seo * 100, 1), "best_practices_min": round(best * 100, 1),
                     "status": "FAIL" if issues else "PASS"})
    return {"status": "FAIL" if failures else "PASS", "checks": rows, "failures": failures,
            "note": "Lab-only simulated Lighthouse 3-run median, not CrUX field data"}


def markdown(report):
    out = ["## OSR Lighthouse 성능 회귀 방지",
           "- 판정: **" + report["status"] + "**",
           "- 기준: 로컬 Lighthouse 모바일 3회 중앙값, 실 사용자 집계 아님",
           "",
           "| 경로 | LCP 중앙값(ms) | 상한(ms) | 성능 중앙점수 | CLS 중앙값 | 판정 |",
           "|---|---:|---:|---:|---:|---|"]
    for row in report["checks"]:
        out.append(f'| {row["route"]} | {row["lcp_median_ms"]} | {row["lcp_budget_ms"]} | '
                   f'{row["performance_median"]} | {row["cls_median"]} | {row["status"]} |')
    for failure in report["failures"]:
        out.append("- 점검 필요: " + failure)
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=Path(".lighthouseci"))
    parser.add_argument("--json", type=Path)
    parser.add_argument("--md", type=Path)
    args = parser.parse_args()
    try:
        report = inspect(args.dir)
    except BudgetError as exc:
        report = {"status": "FAIL", "checks": [], "failures": [str(exc)],
                  "note": "No valid laboratory comparison"}
    result = markdown(report)
    print(result, end="")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(result, encoding="utf-8")
    return 1 if report["status"] != "PASS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
