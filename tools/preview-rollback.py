#!/usr/bin/env python3
"""Read-only OSR GitHub Pages rollback impact preview.

No reset, checkout, revert, branch creation, push, deployment, API calls or
database access. The operator supplies a reviewed candidate SHA; this script
ONLY verifies Git ancestry and lists file paths and change types.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parent.parent
FULL_SHA = re.compile(r"[0-9a-fA-F]{40}\Z")
CRITICAL = {"CNAME", "robots.txt", "sitemap.xml", "site-menu.json",
            "cms/config.js", "privacy/index.html", "contact/index.html"}
PUBLIC_SUFFIXES = {".html", ".css", ".js", ".json", ".xml", ".webp",
                   ".png", ".jpg", ".jpeg", ".svg", ".ico", ".txt"}
REVERSE_CHANGE = {"A": "D", "D": "A", "M": "M", "T": "T"}
LABELS = {
    "public_site": "공개 화면·정적 자산",
    "governance": "배포·보안·운영 설정",
    "documentation": "운영 문서",
    "other": "기타 파일",
}


class PreviewError(Exception):
    pass


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    # Never invoke the shell or an external diff driver, and never execute hooks.
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-c", "diff.external=",
         *args], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode:
        raise PreviewError("Git object or history check failed; inspect repository locally")
    return proc


def validate_sha(value: str, label: str) -> str:
    if not FULL_SHA.fullmatch(value):
        raise PreviewError(label + " must be an unabbreviated 40-character commit SHA")
    return value.lower()


def kind(path: str) -> str:
    if path.startswith(".github/") or path.startswith(("tools/", "tests/")) or path in CRITICAL:
        return "governance"
    if path.startswith("docs/") or path in ("README.md", "CHANGELOG.md"):
        return "documentation"
    if path.startswith(("assets/", "cms/", "portal/", "admin/", "search/")) or Path(path).suffix.lower() in PUBLIC_SUFFIXES:
        return "public_site"
    return "other"


def markdown_escape(value: str) -> str:
    return (value.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace("|", r"\|")
            .replace("\r", r"\r").replace("\n", r"\n")
            .replace(chr(96), "\\" + chr(96)))


def collect(repo: Path, candidate: str, current: str, now: dt.datetime | None = None) -> dict:
    candidate = validate_sha(candidate, "candidate")
    current = validate_sha(current, "current")
    resolved_head = git(repo, "rev-parse", "--verify", "HEAD^{commit}").stdout.decode().strip()
    if current != resolved_head:
        raise PreviewError("current SHA must match checked-out HEAD; preview not created")
    old_type = git(repo, "cat-file", "-t", candidate).stdout.decode().strip()
    if old_type != "commit":
        raise PreviewError("candidate object is not a Git commit")
    if git(repo, "merge-base", "--is-ancestor", candidate, current, check=False).returncode != 0:
        raise PreviewError("candidate is not an ancestor of current; review the history manually")
    raw = git(repo, "diff", "--no-ext-diff", "--no-renames",
              "--name-status", "-z", candidate, current, "--").stdout
    parts = raw.split(b"\0")
    if parts[-1] != b"":
        raise PreviewError("unexpected Git diff output framing")
    parts.pop()
    if len(parts) % 2:
        raise PreviewError("unexpected Git change path framing")
    changes = []
    for index in range(0, len(parts), 2):
        action = parts[index].decode("ascii", errors="replace")
        path = parts[index + 1].decode("utf-8", errors="replace")
        if action not in ("A", "M", "D", "T") or not path:
            raise PreviewError("unsupported Git change type; review manually")
        changes.append({"change": action, "rollback_change": REVERSE_CHANGE[action],
                        "path": path, "area": kind(path),
                        "extra_review": (path in CRITICAL or path.startswith(
                            (".github/workflows/", "cms/", "admin/")))})
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        raise PreviewError("timestamp must contain a timezone")
    counts = {key: sum(x["area"] == key for x in changes) for key in LABELS}
    return {
        "schema_version": 2,
        "comparison_direction": "candidate_to_current",
        "rollback_direction": "current_to_candidate",
        "status": "REVIEW_REQUIRED" if changes else "NO_CHANGES",
        "generated_kst": now.astimezone(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds"),
        "repository": "OSR-KOREA/osr-korea.github.io",
        "public_site": "https://osr.co.kr/",
        "candidate_sha": candidate,
        "current_sha": current,
        "candidate_proven_healthy": False,
        "changes_count": len(changes),
        "areas": counts,
        "extra_review_count": sum(x["extra_review"] for x in changes),
        "changes": changes,
        "scope": "read-only Git history comparison; not a deployment or recovery action",
        "approval_required": True,
    }


def markdown(report: dict) -> str:
    lines = [
        "# OSR 홈페이지 복구 영향 미리보기 (실행 없음)",
        "",
        "- 상태: **" + report["status"] + "**",
        "- 작성(KST): " + report["generated_kst"],
        "- 운영 주소: https://osr.co.kr/",
        "- 복구 후보(운영자가 선정): " + report["candidate_sha"],
        "- 비교 대상(검증된 체크아웃 HEAD): " + report["current_sha"],
        "- 변경 파일: **" + str(report["changes_count"]) + "개**",
        "- 강화 검토 대상: **" + str(report["extra_review_count"]) + "개**",
        "- 후보 커밋이 실제 정상 배포였는지는 **이 도구가 검증하지 않음**",
        "- RE:CARE 별도 저장소·Supabase 데이터·DNS/외부 서비스는 비교하지 않음",
        "",
        "## 변경 파일 구성",
    ]
    for area, label in LABELS.items():
        lines.append("- " + label + ": " + str(report["areas"][area]) + "개")
    lines += ["", "## 복구 영향 파일 목록",
              "후보→현재는 기존 변경, 현재→후보는 전체 파일 상태를 되돌릴 경우의 역방향 영향이다.",
              "부분 복구 PR의 실제 변경은 별도 검토한다.",
              "",
              "| 기존 변경 (후보→현재) | 복구 영향 (현재→후보) | 파일 경로 | 검토 |",
              "|---|---|---|---|"]
    for change in report["changes"]:
        lines.append("| " + change["change"] + " | " + change["rollback_change"] + " | " +
                     markdown_escape(change["path"]) + " | " +
                     ("추가 승인 검토" if change["extra_review"] else "일반 검토") + " |")
    if not report["changes"]:
        lines.append("| 변경 없음 | - | - | - |")
    lines += [
        "",
        "## 수동 승인 후 처리 순서",
        "1. 후보 SHA의 기존 GitHub Actions 통과 기록과 운영 도메인 정상 여부를 **별도로** 확인한다.",
        "2. 복구 범위 및 파일별 영향을 검토하고 승인권자의 결정을 기록한다.",
        "3. 현재 main에서 별도 복구 브랜치와 PR을 생성하여 검토된 변경만 적용한다.",
        "4. integrity, osr-policy-check, browser, audit 네 검사 모두 성공한 뒤 병합한다.",
        "5. 실제 GitHub Pages 배포 후 41개 자원 정합성·29개 공개 페이지·RE:CARE 진입점·내부 링크를 재검증한다.",
        "6. 외부 DB·별도 RE:CARE·DNS 등은 이 범위 밖에서 별도 계획과 승인을 따른다.",
        "",
        "**금지:** 이 보고서를 복구 실행, 정상 배포 인증 또는 강제 푸시 승인으로 해석하지 않는다.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--current", required=True)
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--md", type=Path, required=True)
    args = parser.parse_args()
    try:
        repo = args.repo.resolve(strict=True)
        root = git(repo, "rev-parse", "--show-toplevel").stdout.decode().strip()
        if Path(root).resolve() != repo:
            raise PreviewError("--repo must point to the checkout root")
        destinations = [args.json.resolve(), args.md.resolve()]
        if destinations[0] == destinations[1]:
            raise PreviewError("JSON and Markdown must have different output destinations")
        if any(p == repo or repo in p.parents for p in destinations):
            raise PreviewError("reports must be written outside the checkout")
        result = collect(repo, args.candidate, args.current)
        for destination in destinations:
            destination.parent.mkdir(parents=True, exist_ok=True)
        if any(p.exists() or p.is_symlink() for p in destinations):
            raise PreviewError("report destinations must be new files; overwrite refused")
        # Exclusive creation also rejects a destination created after preflight.
        with destinations[0].open("x", encoding="utf-8") as output:
            output.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        with destinations[1].open("x", encoding="utf-8") as output:
            output.write(markdown(result))
    except (PreviewError, FileNotFoundError, OSError) as exc:
        print("ROLLBACK PREVIEW REJECTED: " + str(exc), file=sys.stderr)
        return 2
    print("OSR rollback preview: " + result["status"] +
          "; changed files " + str(result["changes_count"]) +
          "; no deployment or repository modification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
