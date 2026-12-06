# OSR 복구 후보 증빙대장 및 운영 기준선
기준일 2026-12-06 KST. 대상: OSR-KOREA/osr-korea.github.io, https://osr.co.kr/. RE:CARE 별도 저장소, DB, DNS, 계정, 비용 변경 없음.

## 1. 확인된 기술 증빙
아래 기록은 GitHub Actions 조회 결과이며 운영 승인이나 실제 정상 배포 판정이 아니다.

| 기준 커밋(main 병합) | PR | PR 품질 검증 | 병합 후 확인된 push 검사 | 실제 동일 SHA 운영 도메인 통합검사 | 복구 승인 |
|---|---|---|---|---|---|
| 6645eb51157b53f764c5f3e5051cf2487550268f | #11 | 기존 PR 기록 참고 | [복구](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47552901343), [무결성](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47552901356), [포털](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47552901386), [접근성·성능](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47552901449) 성공 | 미확인 | 미승인 |
| cd4502001e33d1c16d0245e1be9b318c62911cc6 | #12 | [운영정책](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47596685672), [복구](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47596685477), [무결성](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47596685541), [접근성·성능](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47596685512), [브라우저](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47596685516) 성공 | [포털](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47597050553), [접근성·성능](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47597050545), [복구](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47597050568) 성공 | push·schedule·workflow_dispatch 조회에서 해당 통합검사 미확인 | 미승인 |

PR #12 병합 시각: 2026-12-06 11:12:52 KST. 문서와 복구 도구 및 시험만 변경. PR head SHA f412e77fcbf8bd8f2d8b8e487b92792c993547e9와 병합 SHA는 구분한다. PR 성공을 해당 SHA의 실제 공개 배포 성공으로 바꾸어 해석하지 않는다. 포털의 domain job 및 로컬 브라우저 검증은 공개 CDN 바이트 정합성을 확인하는 live-public 검사와 구분한다.

## 2. 증빙 채택 규칙
- 후보는 현재 main의 조상인 전체 40자리 commit SHA로 특정한다. 동일 SHA의 main push 검사 및 실제 배포 기록을 확인한다. 다른 SHA의 성공 기록은 해당 후보의 실운영 증빙으로 인정하지 않는다.
- PR 검사 4종과 추가 변경 전용 검사의 성공은 소스 품질 증빙이다. PR head, 병합 SHA, 검사 이름, 실행 ID, 최종 conclusion을 구분한다. 재실행이 있으면 최신 결과를 확인한다.
- 운영 도메인 통합검사의 실제 success, 5종 단계별 성공 및 PASS 보고서, 비교 파일 범위와 실행시점, 해당 커밋 SHA를 함께 확인한다. 보고서 누락·만료·skip·cancelled·미실행은 미확인 또는 실패로 기록한다.
- 문서·도구 전용 변경으로 live-public push 검사가 실행되지 않았더라도 공개 사이트 정상 증빙을 임의 승계하지 않는다. 필요한 경우 승인된 운영자가 main에서 수동 실행해 해당 SHA를 검증한다.
- GitHub Pages 배포 기록과 실제 공개 도메인 검사는 서로 다른 증빙이다. 공개 사이트 통과 기록도 미래 가용성, 관리자 인증, DB, RE:CARE 업무 무결성이나 복구 승인까지 증명하지 않는다.
- 후보와 현재의 차이는 rollback preview schema v2 보고서로 검토한다. 전체 복구의 역방향 변경과 선택 복구 PR을 구분한다. 미승인 후보의 자동 실행 및 강제 푸시 금지.

## 3. 운영자 기록 양식 (내부 승인 전 빈 양식)
| 항목 | 증빙/판정 |
|---|---|
| 후보 SHA / 현재 SHA | |
| 후보의 PR 및 merge SHA 일치 확인 | |
| PR 검사 / main 검사 ID와 결론 | |
| Pages 배포 ID 및 성공 시점 | |
| 동일 SHA live-public run ID / 5종 판정 / 보고서 보존 경로 | |
| 복구 영향 JSON·Markdown, 추가 검토 대상 | |
| 별도 RE:CARE/DB/DNS 영향 및 제외 범위 | |
| 승인자·승인 범위·재검 기준 | 미승인 |

## 4. 잔여 과제
- 최신 main의 수동 live-public 실행 및 실제 Pages 배포 기록 대조.
- 관리자의 수동 rollback preview 실행 검증과 내부 복구 후보 승인.
- Branch Protection 강제 적용은 이슈 #3에 유지.
- 향후 증빙 자동 연계는 Actions 읽기 권한, 정확한 SHA/실행 이벤트/보고서 일치, 조회 실패 시 미확인 처리부터 검증한다.
- CrUX 실제 집계, 관리자 MFA, 온라인 문의/메일, RE:CARE 인증·중앙 DB는 별도 승인 전 미활성 유지.

관련: [복구 영향 분석](ROLLBACK-READINESS.md), [운영점검](OPERATIONS-MONITORING.md), [PR 품질검증](PR-RELEASE-VALIDATION.md).

## 5. 복구 증빙 일치 검사 도구 (초기 구현)
- `tools/check-recovery-evidence.py`는 운영 도메인 점검 run ID와 후보 전체 SHA, 담당자가 내려받은 `osr-live-health.json`을 비교한다. GitHub 공개 API에서 해당 실행의 최신 메타데이터를 읽거나, 내부적으로 확보한 JSON을 오프라인 입력으로 사용한다. API 키·쓰기 권한·배포 권한은 필요하지 않다. API 차단/조회 실패/자료 누락 시 UNVERIFIED로 종료한다.
- 실행 예시: `python tools/check-recovery-evidence.py --candidate FULL_40_CHAR_SHA --run-id RUN_ID --report /tmp/osr-live-health.json`. 오프라인은 `--run-json /tmp/run.json` 추가. 표기된 값은 자리표시자이며 실제 실행에서는 확인된 값으로 교체한다.
- CONSISTENT_INPUTS는 저장소·워크플로·main·SHA·실행 이벤트·최종 성공 상태·보고서 스키마 및 대상 사이트·시각·5개 단계의 성공/최소 확인 수가 일치한다는 뜻이다. 불일치하면 UNVERIFIED 및 종료코드 1. 증빙 자체의 진위나 배포 성공을 판정하지 않는다.
- **오프라인 메타데이터 및 로컬 보고서는 신뢰되지 않은 입력이다.** 보고서 v2에는 run ID/attempt가 없으므로 같은 실행에서 내려받은 아티팩트인지 자동 증명할 수 없다. 재실행과 시각 일치도 별도 확인한다. 도구는 artifact_provenance_verified, pages_deployment_verified, candidate_proven_healthy, rollback_authorized를 항상 false로 둔다. 조상 관계, Pages 기록, 실제 GitHub 아티팩트 및 운영자 승인 확인은 별도.
- 기존 rollback CI의 시험군에 합성 검사 8개를 추가한다. 외부 API 및 실제 운영 아티팩트 연결의 실증은 아직 미확인이다. 기존 4종 필수 검사와 rollback 검사 성공 전 병합하지 않는다.

## 6. 실행 식별 보강 및 기존 실제 점검 대조
- 실제 기존 운영점검 [47543776802](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543776802): main SHA dee882756b2a52128b3229ab4b5ebb9521a4bb13, push 실행 성공. verify job 145747720043의 실제 로그에서 승인 설정 8개, 공개 소스 118개(의심 노출 0건), 배포 파일 바이트 일치 41개, 공개 페이지 29개, 링크 78/78(31개 경로) 및 최종 PASS 확인. 이 결과는 해당 시점·커밋의 증빙이며 현재 커밋의 검증을 대신하지 않는다.
- 해당 실행에 연결된 아티팩트 ID 15942269544의 이름은 osr-live-public-health, 크기 1324바이트, 조회 당시 만료되지 않았음. 실행 ID 및 SHA가 API 목록의 workflow_run 항목과 일치한다. 아카이브 내부 파일 바이트·출처는 별도 검증이 필요하다.
- 해당 시점의 보고서 생성 소스는 schema v1이므로 현행 v2/v3 대조 도구에서 호환 증빙으로 인정하지 않는다. 당시 별도 성능 검사는 취소되었으며 복구 후보 승인으로 승격하지 않는다.
- 새 GitHub Actions 운영점검 보고서 schema v3는 repository, run_id, run_attempt, event, ref를 execution 필드에 기록한다. 허용된 main 실행이 아니거나 유효한 실행 문맥이 없으면 전체 FAIL. 로컬 생성 v2는 기존 호환성을 유지하지만 실행 식별 근거가 없다.
- 대조 도구는 v3의 정확한 실행 및 재실행 회차가 현재 조회한 메타데이터와 일치해야 CONSISTENT_INPUTS를 반환한다. v2는 기존 항목만 대조하고 execution_binding_matches는 false로 유지한다. v1은 미확인으로 분류한다. v3 일치도 아티팩트 출처, Pages 배포 또는 정상 후보 승인에 해당하지 않는다.
- 합성 시험으로 잘못된 실행 ID·재실행 회차·저장소·이벤트·브랜치·누락 문맥 및 구형 보고서를 검증한다. 신규 PR 병합 이후 동일 SHA 운영점검 및 실제 v3 아티팩트 검증을 별도 수행한다.

## 7. PR #15 병합 및 실제 V3 보고서 실증 (2026-12-06 14:24 KST)
- [PR #15](https://github.com/OSR-KOREA/osr-korea.github.io/pull/15) 필수 4종 및 복구 검사 성공 후 main 3164a41e02e381c2558410a1bdc65ccd006b4676 병합. 복구 27개·보고서 20개 합성시험 성공.
- 동일 SHA [운영 도메인 검사 47612917716](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47612917716) 성공. 실제 로그와 다운로드 JSON 모두 정책 8개, 공개 소스 125개(의심 노출 0건), 배포 일치 41개, 공개 페이지 29개, 링크 78/78, 5종 성공 및 PASS를 확인.
- [아티팩트 15971968630](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47612917716/artifacts/15971968630)을 GitHub 연결 도구에서 실제 ZIP 다운로드. 1486바이트, SHA-256 60646d18664475f249372b4b6b3ad4737c2d4efec0a9d1c754b35339a1fa973d가 API 메타데이터와 정확히 일치. ZIP CRC 정상, JSON·Markdown 2개 파일 확인. JSON schema 3, 실행 47612917716/회차 1, main push, 동일 SHA, 2026-12-06 14:24:42 KST 확인. 아티팩트 보존 만료 예정 2027-01-05 14:24:42 KST.
- 도구의 신규 ZIP 모드는 `--archive /tmp/osr-live-public-health.zip --artifact-json /tmp/artifact.json`을 기존 `--report` 대신 사용한다. artifact.json은 해당 아티팩트의 GitHub API 단일 객체(목록 전체 아님)이다. 4MiB 압축 크기 및 파일당 1MiB 제한, 정확한 두 파일명·SHA256·크기·저장소 ID·run ID·SHA·main·미만료 검증. 압축 해제 파일을 생성하지 않는다. 불일치/변조/누락은 UNVERIFIED. `archive_digest_and_identity_match`는 제공된 메타데이터와 ZIP의 일치만 의미한다. 오프라인 메타데이터는 신뢰되지 않으며 출처/배포/승인을 자동 확정하지 않는다.
- 운영자가 실제 GitHub에서 내려받은 위 아카이브의 무결성은 확인했지만, 신규 CLI의 실제 API 실행과 GitHub Pages 배포 기록, 관리자 수동 복구 승인, 별도 RE:CARE 및 DB 업무 기능은 아직 검증하지 않았다. 자동 복구 및 강제 푸시 금지.
