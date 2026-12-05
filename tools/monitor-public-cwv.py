#!/usr/bin/env python3
"""Read-only monitoring of privacy-aggregated Chrome UX Report public field metrics.

No visit telemetry, IP, cookies, raw events, paid service, or admin credentials.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

ORIGIN = "https://osr.co.kr"
PAGES = {"home": ORIGIN + "/", "library": ORIGIN + "/library/", "contact": ORIGIN + "/contact/"}
DEVICES = ("PHONE", "DESKTOP")
METRICS = (("LCP", "largest_contentful_paint", 2500, "ms"),
           ("INP", "interaction_to_next_paint", 200, "ms"),
           ("CLS", "cumulative_layout_shift", 0.1, ""))
API = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"


class MonitorError(Exception):
    """Never include a secret or URL in error messages."""


def parse_record(body, scope, device):
    record = body.get("record")
    if not isinstance(record, dict) or not isinstance(record.get("metrics"), dict):
        raise MonitorError("Unexpected CrUX schema")
    results = {}
    for name, key, good, _unit in METRICS:
        item = record["metrics"].get(key)
        raw = item.get("percentiles", {}).get("p75") if isinstance(item, dict) else None
        try:
            p75 = float(raw) if raw is not None else None
        except (ValueError, TypeError):
            p75 = None
        if p75 is not None and not (0 <= p75 < 1000000):
            raise MonitorError("Unexpected CrUX percentile value")
        results[name] = {"p75": p75, "rating": "good" if p75 is not None and p75 <= good
                         else "needs_attention" if p75 is not None else "unavailable"}
    period = record.get("collectionPeriod") or {}
    def date_part(value):
        if not isinstance(value, dict):
            return None
        try:
            return dt.date(int(value["year"]), int(value["month"]), int(value["day"])).isoformat()
        except (KeyError, ValueError, TypeError):
            return None
    return {"scope": scope, "device": device, "status": "available", "metrics": results,
            "period": {"first": date_part(period.get("firstDate")),
                       "last": date_part(period.get("lastDate") or period.get("endDate"))}}


def fetch(key, scope, device, opener=urllib.request.urlopen):
    request_data = {"formFactor": device}
    if scope == "origin":
        request_data["origin"] = ORIGIN
    else:
        request_data["url"] = PAGES[scope]
    req = urllib.request.Request(
        API + "?" + urllib.parse.urlencode({"key": key}),
        data=json.dumps(request_data).encode("ascii"),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "OSR-Aggregate-Field-Performance/1.0"},
        method="POST",
    )
    try:
        with opener(req, timeout=22) as response:
            if response.status != 200:
                raise MonitorError("Unexpected CrUX HTTP status")
            content = response.read(400001)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"scope": scope, "device": device, "status": "no_data", "metrics": {}}
        raise MonitorError("CrUX API HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise MonitorError("CrUX API network or timeout error") from None
    if len(content) > 400000:
        raise MonitorError("CrUX response too large")
    try:
        body = json.loads(content)
    except (UnicodeDecodeError, ValueError):
        raise MonitorError("Invalid CrUX JSON response") from None
    return parse_record(body, scope, device)


def collect(key, query=fetch):
    report = {"source": "Google CrUX API: aggregated public field data", "origin": ORIGIN,
              "checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "records": []}
    if not key:
        report["status"] = "not_configured"
        return report
    available = set()
    for device in DEVICES:
        entry = query(key, "origin", device)
        report["records"].append(entry)
        if entry["status"] == "available":
            available.add(device)
    for scope in PAGES:
        for device in DEVICES:
            report["records"].append(query(key, scope, device) if device in available
                                     else {"scope": scope, "device": device,
                                           "status": "no_data", "metrics": {}})
    report["status"] = "data_available" if available else "no_data"
    return report



def assess(report):
    """Turn public CrUX aggregates into a grounded operations decision."""
    if report["status"] in ("not_configured", "error"):
        state = "setup_required" if report["status"] == "not_configured" else "request_error"
        return {"state": state, "available": 0, "missing": 8, "attention": [],
                "next_action": "API 키 설정 필요" if state == "setup_required" else "API 연결 및 응답 오류 점검"}
    available = [row for row in report["records"] if row.get("status") == "available"]
    missing = len(report["records"]) - len(available)
    attention = []
    unknown_metrics = 0
    for row in available:
        for name, _key, _limit, _unit in METRICS:
            metric = row.get("metrics", {}).get(name, {})
            if metric.get("rating") == "needs_attention":
                attention.append({"scope": row["scope"], "device": row["device"],
                                  "metric": name, "p75": metric.get("p75")})
            elif metric.get("rating") != "good":
                unknown_metrics += 1
    if not available:
        state, action = "insufficient_sample", "표본 부족으로 실측 판단 보류 및 다음 점검 재확인"
    elif attention:
        state, action = "needs_attention", "기준 초과 지표의 원인 조사 및 개선과제 검토"
    elif missing or unknown_metrics:
        state, action = "partial_data", "미제공 경로·기기 및 지표 추이를 추가 관찰"
    else:
        state, action = "good", "실측 기준 유지 여부를 정기 점검"
    return {"state": state, "available": len(available), "missing": missing,
            "missing_metrics": unknown_metrics, "attention": attention, "next_action": action}


def markdown(report):
    labels = {"not_configured": "API 키 미설정 · 조회하지 않음",
              "no_data": "실제 사용자 표본 부족 · 집계자료 없음",
              "data_available": "실제 Chrome 사용자 집계 조회 완료",
              "error": "조회 오류 · 지표 확정 불가"}
    out = ["## OSR 공개 Core Web Vitals (CrUX)",
           "- 상태: **" + labels[report["status"]] + "**",
           "- 조회 시각 UTC: " + report["checked_utc"],
           "- 소스: Google의 과거 약 28일 Chrome 이용 경험 집계, Lighthouse 실험실 점수 아님",
           "- 별도의 방문자 추적 스크립트, 쿠키, IP, 세션 및 원시 이벤트 수집 없음",
           "",
           "| 구분 | 기기 | 집계 상태 | LCP p75 | INP p75 | CLS p75 |",
           "|---|---|---|---:|---:|---:|"]
    for entry in report["records"]:
        values = []
        for name, _key, _limit, unit in METRICS:
            num = entry.get("metrics", {}).get(name, {}).get("p75")
            values.append("없음" if num is None else f"{num:g}{unit}")
        out.append("| " + entry["scope"] + " | " + entry["device"] + " | "
                   + entry["status"] + " | " + " | ".join(values) + " |")
    if report["status"] == "not_configured":
        out.append("- 활성화 필요: OSR_CRUX_API_KEY GitHub Actions Secret 설정. 키가 없으면 외부 요청 0건.")
    available_periods = [item.get("period") for item in report["records"]
                         if item.get("status") == "available" and item.get("period")]
    if available_periods:
        dates = [(p.get("first"), p.get("last")) for p in available_periods
                 if p.get("first") and p.get("last")]
        if dates:
            out.append("- 측정 집계 기간: " + min(p[0] for p in dates)
                       + " ~ " + max(p[1] for p in dates))
    if report["status"] == "no_data":
        out.append("- 표본 부족은 속도 0ms나 100점이 아님. 과도한 방문자 트래킹 없이 차후 재확인.")
    if report["status"] == "error":
        out.append("- 에러 유형: " + report["error"])
    decision = assess(report)
    out.extend(["", "### 운영 점검 판정"])
    statuses = {"setup_required": "API 연결 필요", "request_error": "API 오류 — 실측 판단 불가",
                "insufficient_sample": "표본 부족 — 실측 판단 불가",
                "needs_attention": "개선 검토 필요", "partial_data": "부분 자료 — 전체 양호 판정 보류",
                "good": "모든 조회 대상의 지표 양호"}
    out.append("- 판정: **" + statuses[decision["state"]] + "**")
    out.append("- 집계 존재 경로·기기 조합: " + str(decision["available"])
               + "/" + str(len(report["records"]) or 8))
    for item in decision["attention"]:
        out.append("- 확인 필요: " + item["scope"] + "/" + item["device"]
                   + " " + item["metric"] + " p75=" + str(item["p75"]))
    out.append("- 다음 조치: " + decision["next_action"])
    out.append("- 좋은 지표 기준(p75): LCP ≤ 2500ms, INP ≤ 200ms, CLS ≤ 0.1")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("crux-summary.json"))
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    try:
        result = collect(os.getenv("OSR_CRUX_API_KEY", "").strip())
    except MonitorError as exc:
        result = {"status": "error", "origin": ORIGIN,
                  "source": "Google CrUX API",
                  "checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                  "records": [], "error": str(exc)}
    result["assessment"] = assess(result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = markdown(result)
    print(lines, end="")
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(lines, encoding="utf-8")
    return 1 if result["status"] == "error" else 0


if __name__ == "__main__":
    raise SystemExit(main())
