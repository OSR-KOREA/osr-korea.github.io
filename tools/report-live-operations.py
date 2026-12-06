#!/usr/bin/env python3
"""Turn completed OSR read-only public checks into a fail-closed operations report.

Never stores credentials, cookies, individual visitors or API responses. Does
not conflate public uptime checks with browser UX/CrUX or private auth tests.
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo

FULL_SHA = re.compile(r"[0-9a-f]{40}\Z")
POSITIVE_ID = re.compile(r"[1-9][0-9]{0,19}\Z")
REPO = Path(__file__).resolve().parent.parent

CHECKS = {
    "policy": (
        re.compile(r"^OSR configuration policy: PASS; checked files (\d+); findings 0$", re.M),
        8,
    ),
    "exposure": (
        re.compile(r"^Public source exposure audit: PASS; (\d+) inspected files; 0 possible exposures$", re.M),
        25,
    ),
    "revision": (
        re.compile(r"^PASS (\d+) deployed public HTML, search/detail JS and interior CSS assets byte-identical to checked-out revision$", re.M),
        41,
    ),
    "public": (
        re.compile(r"^PASS live public domain smoke: (\d+) public pages, SEO, image, 404, RE:CARE$", re.M),
        25,
    ),
    "links": (
        re.compile(r"^PASS deployed internal links and assets (\d+)/(\d+) across (\d+) public pages$", re.M),
        65,
    ),
}


def evaluate(logs: dict[str, str], now: dt.datetime | None = None, revision: str = "",
             outcomes: dict[str, str] | None = None, checkout_revision: str = "",
             ref: str = "", run_id: str = "", run_attempt: str = "") -> dict:
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        raise ValueError("Time must be timezone aware")
    outcomes = outcomes if outcomes is not None else {}
    assessments = {}
    for name, (regex, minimum) in CHECKS.items():
        raw = logs.get(name, "")
        step_status = outcomes.get(name, "")
        match = regex.search(raw)
        value = None
        detail = "no verified PASS marker" if not match else ""
        valid = bool(match)
        if match:
            counts = [int(x) for x in match.groups()]
            value = counts[0]
            if any(n <= 0 for n in counts):
                valid, detail = False, "nonpositive verification count"
            elif value < minimum:
                valid, detail = False, f"verified count below conservative guardrail {minimum}"
            elif name == "links" and (counts[0] != counts[1] or counts[2] < 25):
                valid, detail = False, "deployed links unequal or public routes too few"
        if step_status != "success":
            valid = False
            detail = "GitHub step not successful: " + (step_status if step_status in ("failure", "cancelled", "skipped") else "missing or unknown")
        assessments[name] = {
            "status": "PASS" if valid else "FAIL",
            "step_outcome": step_status or "missing",
            "count": value,
            "detail": detail if not valid else "completed and checked",
        }
    valid_revision = bool(FULL_SHA.fullmatch(revision))
    valid_checkout = bool(FULL_SHA.fullmatch(checkout_revision))
    valid_run = bool(POSITIVE_ID.fullmatch(run_id) and POSITIVE_ID.fullmatch(run_attempt))
    identity_ok = (valid_revision and valid_checkout and revision == checkout_revision
                   and ref == "refs/heads/main" and valid_run)
    status = "PASS" if identity_ok and all(v["status"] == "PASS" for v in assessments.values()) else "FAIL"
    return {
        "schema_version": 3,
        "status": status,
        "checked_utc": now.astimezone(dt.timezone.utc).isoformat(timespec="seconds"),
        "checked_kst": now.astimezone(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds"),
        "source_revision": revision if valid_revision else None,
        "evidence_identity": {
            "status": "PASS" if identity_ok else "FAIL",
            "checkout_revision": checkout_revision if valid_checkout else None,
            "main_ref": ref == "refs/heads/main",
            "run_id": run_id if POSITIVE_ID.fullmatch(run_id) else None,
            "run_attempt": run_attempt if POSITIVE_ID.fullmatch(run_attempt) else None,
        },
        "site": "https://osr.co.kr/",
        "check_type": "public deployed availability + revision parity; not visitor performance",
        "checks": assessments,
        "next_action": (
            "정기 현황 유지, 실패 유무와 변경 이력 확인"
            if status == "PASS"
            else "GitHub Actions 실패 단계 및 운영 도메인 배포·HTTPS·정적 자원 상태 점검"
        ),
    }


def markdown(report):
    lines = [
        "## OSR 공개 홈페이지 정기 운영점검",
        "- 점검 결과: **" + report["status"] + "**",
        "- 점검일시(KST): " + report["checked_kst"],
        "- 대상: https://osr.co.kr/",
        "- 소스 커밋: " + (report["source_revision"] or "미확인"),
        "- 실행 신원 확인: " + report["evidence_identity"]["status"],
        "- 체크아웃 커밋: " + (report["evidence_identity"]["checkout_revision"] or "미확인"),
        "- main 대상: " + ("확인" if report["evidence_identity"]["main_ref"] else "미확인"),
        "- Actions 실행 ID / 시도: " + (report["evidence_identity"]["run_id"] or "미확인") + " / " + (report["evidence_identity"]["run_attempt"] or "미확인"),
        "- 검증 유형: 승인된 운영 설정 · 공개 인증정보 노출 · 배포 소스 일치 · HTTPS/공개 페이지 · 내부 링크·정적 자원",
        "- 방문자 개인정보, 세션, 인증, 실제 이용자 Core Web Vitals를 측정하지 않음",
        "",
        "| 검사 | 판정 | GitHub 실행 결과 | 확인 개수 | 비고 |",
        "|---|---|---|---:|---|", 
    ]
    labels = {
        "policy": "승인된 운영 모드·도메인·문의/통계 정책",
        "exposure": "공개 코드·문서 비밀키 노출 검사",
        "revision": "실제 배포 파일/소스 일치",
        "public": "공개 페이지·SEO·RE:CARE",
        "links": "링크·정적 자원",
    }
    for name, row in report["checks"].items():
        count = "미확인" if row["count"] is None else str(row["count"])
        lines.append(f'| {labels[name]} | {row["status"]} | {row["step_outcome"]} | {count} | {row["detail"]} |')
    lines += [
        "",
        "- 후속 조치: " + report["next_action"],
        "- 주의: CrUX(공개 Chrome 실측 집계), Lighthouse 실험실 검사, Supabase 운영 권한 검증과는 별도 판정",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    for key in CHECKS:
        parser.add_argument("--" + key, type=Path, required=True)
        parser.add_argument("--outcome-" + key, default="", help="GitHub Actions step outcome (success/failure/skipped/cancelled)")
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--md", type=Path, required=True)
    args = parser.parse_args()
    log_map = {}
    for name in CHECKS:
        path = getattr(args, name)
        if path.is_file():
            log_map[name] = path.read_text(encoding="utf-8", errors="replace")[-300_000:]
        else:
            log_map[name] = ""
    step_outcomes = {name: getattr(args, "outcome_" + name) for name in CHECKS}
    try:
        checked = subprocess.run(["git", "rev-parse", "--verify", "HEAD^{commit}"],
                                 cwd=REPO, capture_output=True, text=True,
                                 check=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        checked = ""
    result = evaluate(log_map, revision=os.environ.get("GITHUB_SHA", ""),
                      checkout_revision=checked, ref=os.environ.get("GITHUB_REF", ""),
                      run_id=os.environ.get("GITHUB_RUN_ID", ""),
                      run_attempt=os.environ.get("GITHUB_RUN_ATTEMPT", ""),
                      outcomes=step_outcomes)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.md.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    note = markdown(result)
    args.md.write_text(note, encoding="utf-8")
    print(note, end="")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
