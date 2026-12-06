# OSR GitHub Actions 무결성 및 배포 검증 운영기준

작성일: 2026-12-06(KST)  
대상: `OSR-KOREA/osr-korea.github.io` / `main`  
추진 목적: PR 검증 설정의 실수·삭제·비정상적인 우회를 **병합 전에 탐지**한다.

## 1. 보호 범위

`tools/qa-workflow-integrity.py`가 GitHub Actions YAML을 구조적으로 파싱하고 다음 **6개 워크플로**의 핵심 구성요소를 점검한다.

| 파일 | 필수 Job | 핵심 조건 |
|---|---|---|
| `osr-workflow-integrity.yml` | `integrity` | 모든 PR 실행, 검증 자체의 재귀 점검 |
| `osr-operation-policy.yml` | `osr-policy-check` | 모든 PR 실행, 승인된 운영 설정 검증 |
| `osr-browser-qa.yml` | `browser` | 모든 PR 실행, 전체 화면·검색·인증 오류·보안 회귀 |
| `osr-quality-baseline.yml` | `audit` | 모든 PR 실행, 접근성·Lighthouse·성능 예산 |
| `osr-live-public.yml` | `verify` | 운영 `main` 배포/정기점검과 증빙 보관 |
| `osr-rollback-preview.yml` | `preview` | 관리자 수동 SHA 입력, PR 검증, Git 읽기 전용 비교 및 외부 보고서 출력 |

필수 확인 사항은 다음과 같다.

- PR용 필수 검사에 경로 필터를 걸지 않아 문서만 변경해도 체크가 생성되도록 유지.
- `main` push 검증 삭제·필수 Job 이름 교체·필수 검사 실행 명령 누락을 탐지.
- `pull_request_target` 등 리뷰 없이 권한이 변경되는 이벤트를 감지.
- `permissions: contents: read`, `actions/checkout@v6`, `persist-credentials: false` 상태를 검증.
- 필수 Job·Step의 임의 생략 조건, 오류를 무시하는 `continue-on-error` 또는 필수 명령 뒤 `|| true` 등 오류 은폐를 탐지.
- 운영 도메인 검증은 정책·노출 검사·배포 파일·공개 HTTPS·자원 링크의 증빙을 누락 없이 운영자 보고서로 기록하고, 실패 시에도 보고 파일을 남김.
- **운영보고서 단계 상태 위조 방지:** `--outcome-policy`·`--outcome-exposure`·`--outcome-revision`·`--outcome-public`·`--outcome-links`가 실제 `steps.check_*.outcome`에 연결됐는지 점검. 임의 `success` 하드코딩, 체크 ID 삭제·중복, 필수 판정 인자 제거를 탐지한다.
- **운영 프로브의 실제 실패 전파 보장:** 5개 점검의 `shell: bash`와 `set -o pipefail` 선행 선언을 필수로 검사한다. 필수 명령을 `| tee`로 기록하면서 뒤쪽 명령의 종료코드만 반영하거나, `set +o pipefail`·`set +e`·`|| true`로 실패를 무시하는 구성을 차단한다. Bash 실행 계약시험은 실패한 Python 프로브가 `tee`에 가려지는 상황을 직접 재현한다.
- 복구 증빙 관련 도구/시험 PR·push 경로 및 보고서 시험 명령 보호, 운영 기준선·복구 도구 변경 후 main push에서 실제 운영점검을 실행하도록 하는 경로를 보호한다. 기존 예약 주기와 읽기 전용 권한은 유지한다.
- YAML 중복 키와 구문 오류로 서로 다른 도구가 다르게 해석하는 상황을 실패 처리.

## 2. 검사 실행 체계

- 새 독립 검사: `OSR workflow integrity / integrity` — 모든 Pull Request에서 실행.
- 기존 검사 보완: `OSR operational governance / osr-policy-check` 안에서도 같은 무결성 검사를 먼저 실행. 독립 워크플로 파일을 막 추가한 PR에서도 운영 정책 검사 경로를 통해 검증 가능.
- YAML 파서는 `PyYAML==6.0.2`로 버전 고정하고 **BaseLoader**로 `on` 필드의 잘못된 불리언 변환을 방지.
- 테스트: `tests/test_workflow_integrity.py`, **44개 변조·설정 회귀 계약시험(PR #16 기준)**. 후속 기준선·복구 변경 시 운영 도메인 검사 트리거를 보호하는 시험 2개 추가(후속 PR 검증 결과 별도 확인).
- 데이터 처리: 공개 워크플로 파일·소스 코드만 읽음. 방문자 정보, 사용자 IP, 쿠키, 인증 정보, GitHub 비밀키 값에 접근하지 않음.
- 결제나 유료 외부 서비스 연결 없음. 기존 GitHub Actions 실행 범위 안에서 수행.

## 3. 운영자 실행 및 장애 대응

일반 변경 시 브랜치에서 Pull Request를 만들고 다음 결과를 모두 확인한다.

| 중요도 | 검증 | 실패 시 조치 |
|---|---|---|
| 필수 | `integrity` | 워크플로 `on` 이벤트·job 이름·권한·필수 명령·실패 억제 구문 분석 |
| 필수 | `osr-policy-check` | 문의·통계·MFA·도메인·RE:CARE 운영 상태 변경 승인 여부 확인 |
| 필수 | `browser` | 화면·CSS·검색·방문자 동선·관리자 인증 오류·비밀정보 노출 검사 |
| 필수 | `audit` | 접근성 58조합·Lighthouse 3페이지×3회 성능 예산 확인 |
| 배포 후 | `verify` | HTTPS·29개 공개 경로·배포 파일·78개 링크·RE:CARE 진입점 확인 |

검사 실패 시 체크를 무조건 끄거나 `continue-on-error`를 추가해 우회해서는 안 된다. 정식 운영 승인에 따른 변경이라면 **워크플로 변경 사유, 수정 대상 검증 정책, 계약시험, 운영문서**를 동일 PR에서 함께 검토한다.

## 4. 검증 범위의 한계

- **CI에서 오류를 발견한다는 사실과 GitHub가 PR 병합을 강제로 막는다는 사실은 다르다.** `main` 브랜치 보호/Ruleset 활성화는 관리자의 별도 설정이다.
- 변경자가 무결성 검사 코드와 워크플로를 동시에 삭제·우회하는 행위를 GitHub 보안 설정 없이 기술적으로 완전히 차단할 수 없다. 관리자 보호 설정 후에야 필수 검사 실패가 병합 권한 통제로 연결된다.
- 워크플로의 정적인 YAML 구조를 점검하므로 타사 Actions 자체의 신뢰성·원격 코드 안전성·Supabase 실제 권한의 완전한 보장을 의미하지 않는다.
- 기존 홈페이지 공개 상태 `analyticsEnabled:false`, `contactEnabled:false`, `mfaEnabled:false`를 유지하며 RE:CARE 별도 저장소는 변경하지 않는다.
- 성능검증은 실험실 환경의 Lighthouse 지표이며 실사용자 CrUX 집계와 다르다.

## 5. 적용 이후 확인 및 관리

실제 PR 실행·브라우저 검증·승인 자료는 [CI 워크플로](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-workflow-integrity.yml)와 [브랜치 보호 운영결정 이슈 #3](https://github.com/OSR-KOREA/osr-korea.github.io/issues/3)로 추적한다.

고정 검증 기준을 변경해야 할 경우 운영자 또는 승인권자가 변경 사유·새 필수 검사 목록·검증 증거를 기록한 뒤 `main`에 반영한다. 최초 도입 시험 결과는 해당 변경 PR 및 GitHub Actions에 보존한다.

관련: [PR 변경관리 절차](PR-RELEASE-VALIDATION.md), [브랜치 보호 적용 준비](BRANCH-PROTECTION-READY.md), [정기 운영·사고 대응](OPERATIONS-MONITORING.md).

## 6. 도입·음성 시험 검증 결과 (2026-12-06 KST)

- [정상 도입 PR #6](https://github.com/OSR-KOREA/osr-korea.github.io/pull/6): [무결성 47547085699](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547085699) **5개 파일 PASS · 계약시험 23/23**, [정책 47547085770](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547085770), [브라우저 47547085825](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547085825), [접근성·성능 47547085766](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547085766) 모두 성공 후 병합.
- [고의 위반 PR #7](https://github.com/OSR-KOREA/osr-korea.github.io/pull/7): 브라우저 필수 검사의 PR 경로를 문서만 포함하도록 축소. [무결성 47547549940](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547549940) 및 [운영 정책 47547550011](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547550011) 모두 `pull_request filtered; required check may never run` 경고와 의도한 Failure를 확인.
- PR #7은 **병합하지 않고 종료**. 시험 브랜치의 `osr-browser-qa.yml`을 원본과 동일한 SHA로 복원하고 차이 파일 0개 확인.
- 현재 PR 병합 검토 체크는 **4개**: `integrity`, `osr-policy-check`, `browser`, `audit`. 이는 CI 자체 검사이며 GitHub Branch Protection 강제 적용과 구분한다.
