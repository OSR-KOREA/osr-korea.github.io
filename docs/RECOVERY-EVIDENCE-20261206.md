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
