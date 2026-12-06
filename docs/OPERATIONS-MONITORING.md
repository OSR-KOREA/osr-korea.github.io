# OSR 홈페이지 V1.8.0 통합 운영점검·사고 대응 매뉴얼

작성 기준: 2026-12-06(KST)  
서비스: https://osr.co.kr/  
저장소: `OSR-KOREA/osr-korea.github.io` (`main`)  
관련 별도 서비스: https://osr-korea.github.io/RECARE/ (기능·데이터 수정 대상 아님)

## 1. 운영 원칙

- 공개 홈페이지의 가용성·배포 정합성·접근성·성능·정보노출 여부를 **구분하여 검증**한다.
- 점검 스크립트는 공개 사이트의 응답과 저장소 공개 파일만 확인하며 관리자 계정으로 로그인하거나 개인정보를 제출하지 않는다.
- 기존 CMS의 `analyticsEnabled:false`, `contactEnabled:false`, `mfaEnabled:false`를 임의로 변경하지 않는다. 특히 관리자 실제 인증 강화 여부는 별도 승인·실계정 검증 과업이다.
- Google CrUX API 키는 공개 소스 또는 보고서에 기재하지 않고 `OSR_CRUX_API_KEY` GitHub Actions Secret으로만 제공한다.
- GitHub Actions 결과의 `success`와 **실제 운영 기능의 완전한 무결성**은 동일하지 않다. 표본 부족·미측정은 양호로 표현하지 않는다.

## 2. 정기점검 및 배포점검

- 운영 기준선과 복구 도구 변경도 main push 실제 도메인 검증 대상에 포함하도록 후속 개선한다. 변경 후 동일 SHA 증빙을 확보하며 과거 PASS를 승계하지 않는다. [기준선](OPERATIONS-BASELINE-V1.8.0.md) 참조.

| 점검 | 주기·실행 조건 | 범위 | 증빙 |
|---|---|---|---|
| 복구 영향 분석(수동) | 운영 승인 전 후보 SHA 입력 시만 실행 | 후보와 현재 소스 간 변경 파일·보안 영향 분류(코드·DB·배포 미수정) | [rollback impact preview](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-rollback-preview.yml), JSON·Markdown(30일) |
| 실제 운영 도메인 정기점검 | 월·목 11:31 KST(GitHub 예약 실행 지연 가능), 수동 실행, 공개 소스 변경 | 운영 주소 파일·SEO·404·링크·정적 자원·RE:CARE 진입점·비밀키 노출 검사 | [live public smoke](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-live-public.yml), 운영판정 JSON·Markdown(30일) |
| CrUX 실제 방문자 집계 | 월 11:13 KST, 수동 실행 | LCP/INP/CLS p75, 모바일·PC, 메인·자료실·문의 | [public CWV](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-public-cwv.yml), 집계 JSON(30일) |
| 소스 변경 브라우저 QA | `main` 공개 화면 코드 변경과 Pull Request | 화면·반응형 메뉴·CSS 동일성·인증 오류 모의·검색·게시물·공개 비밀키 검사 | [browser QA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-browser-qa.yml) |
| Lighthouse·접근성 | main 변경, Pull Request, 수동 | 29개 경로 × 2개 폭 접근성, 대표 3개 경로 × 3회 성능, 성능 예산 | [quality baseline](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-quality-baseline.yml), 점검 아티팩트(7일) |

예약 작업은 GitHub Actions 스케줄로 설정된 것이며 메시지·이메일 발송을 자동 보장하는 알림 서비스는 아니다. 반복적인 실행 여부와 성공·실패는 저장소 Actions 화면에서 확인한다.

## 3. 공개 도메인 합격 기준과 해석

- **Credential guard**: 공개 HTML/JS/CSS/JSON/문서/워크플로 YAML에 보안상 금지된 개인키·서비스 비밀키·액세스 토큰 형태가 없는지 확인. GitHub 공개키(`sb_publishable_`) 자체는 금지 비밀값이 아님. 검출시 로그는 *파일 경로·규칙명*만 보여주고 값은 숨긴다. 별도 RE:CARE 저장소는 검사 대상에 포함되지 않는다.
- **Revision parity**: sitemap의 공개 HTML, 기능 페이지, 검색 JS, CSS와 주요 사진 등을 포함한 최소 41개 현재 배포 파일을 해당 커밋의 소스 바이트와 비교한다. GitHub Pages 배포 대기 중이면 제한 시간 동안 재검증한다.
- **Domain/SEO smoke**: HTTPS, 공개 sitemap, robots, canonical/OG, OG 이미지, 404의 비색인 표기, RE:CARE 진입점.
- **Links/assets**: 공개 페이지와 기능 경로에서 수집된 same-origin 링크·이미지·CSS/JS 경로가 정상인지 확인. 지난 기준 78개로, 페이지 증가에 따라 정상적으로 늘어날 수 있다.
- 5종 검사(**승인된 운영 설정**·공개 비밀키 검사·배포 자산 소스 일치·HTTPS/공개 메타데이터·내부 링크/정적 자원)의 **서로 독립적인 PASS 근거**가 있어야 통합 운영점검은 PASS. 중단된 실행·로그 누락·탐지 실패는 FAIL.
- **이중 확인 방식(보고서 v2 이상):** 로그의 성공 문구 외에 실제 GitHub Actions 각 단계의 `steps.<id>.outcome`이 반드시 `success`여야 한다. `failure`·`cancelled`·`skipped`·결과값 누락이 하나라도 있으면 보고서 `FAIL`. 결과 JSON·Markdown에 단계 판정을 표시하며 비밀값이나 개인 데이터는 포함하지 않는다. 로그에 과거 `PASS` 문구만 남은 상황을 성공으로 오인하는 것을 방지한다.
- **파이프라인 실패 전파:** 공개 점검 5개 항목(운영 설정·비밀정보·배포 파일·페이지·링크)의 실행 셸을 명시적으로 Bash로 고정하고, 로그 저장용 `tee` 이전에 `set -o pipefail`을 선언한다. 검사 프로그램이 오류 종료했을 때 `tee` 자체가 성공하더라도 실제 단계는 실패해야 한다. 보고서의 `outcome=success`와 로그 PASS의 동시 확인은 이 실패 전파를 전제로 한다.
- 이미 공개된 정보에 대하여 CI를 통과했다고 실사용자의 문의 접수·이메일 발송·관리자 MFA까지 검증됐다고 주장하지 않는다.

## 4. 상황별 조치 및 판단 기준

| 구분 | 경보 징후 | 담당자 우선조치 | 종료 근거 |
|---|---|---|---|
| **긴급(P0)** | 게시된 파일에서 실제 비밀키·인증토큰 발견 | 접근키 즉시 폐기·재발급, 노출 범위/시간대 점검, 공개 파일·배포 캐시 정리, 승인권자에게 보고. Git 기록 삭제만으로 노출 해소 간주 금지 | 키 폐기 확인, 새 공개 검사 통과, 처리 이력 기록 |
| **높음(P1)** | 운영 도메인 HTTPS 불통, 다수 공개 페이지 오류, 배포 소스 불일치 지속 | GitHub Pages 상태·DNS·배포 워크플로 확인, 마지막 성공 커밋 비교, 필요 시 해당 변경 롤백 후 smoke 재실행 | 운영 도메인 응답·페이지·정적 자원 재검증 통과 |
| **높음(P1)** | 중요 링크/이미지·RE:CARE 진입점 불통 | 원본 주소 및 승인된 연계 경로 확인, 링크 수정·재배포. 별도 RE:CARE 기능은 별도 저장소에서 검증 | 링크 검사·운영 페이지 통과 |
| **보통(P2)** | 브라우저 레이아웃/접근성 회귀, Lighthouse 예산 초과 | 변경 자산·빌드 CSS·이미지 로딩 분석 → 수정 → 동일 환경 재측정. 무단으로 기준을 높이지 않음 | 150개 조합 브라우저 QA, 58개 접근성, 3×3 Lighthouse 예산 검증 |
| **관찰** | CrUX API 키 미설정, 표본 부족, 기기별 부분 데이터 | 사용 승인과 API 키 등록 여부 확인. 표본 부족이면 기다려서 재조회하며 0ms/100점으로 단정 금지 | 키 설정 후 실제 데이터 조회 또는 표본 미제공 상태 기록 |

P0/P1/P2는 **운영 대응 우선순위 제안**이며 기관의 별도 공식 보안사고 등급체계가 있다면 그 기준이 우선한다.

## 5. 역할분담과 환류

- **홈페이지 운영 담당자:** GitHub Actions 정기 결과 확인, 실패 항목 분류, 운영 기록 업데이트, 개선사항 담당자 지정.
- **개발·기술 담당자:** 실패 재현, 원인 분석, 소스/이미지/CSS/링크 수정, 자동시험 추가 및 배포 후 검증.
- **승인권자:** 공개 콘텐츠·비용·개인정보 처리·관리자 보안 정책 변경의 승인 판단, 비상 복구·외부 고지 필요 여부 결정.
- **격주 운영 검토:** 실패 횟수·소스 일치·링크 검증·접근성·성능 예산·CrUX 자료 상태를 비교하고 다음 변경작업의 우선순위에 반영.

## 6. 최근 확정 기준과 후속 과제

- [운영점검 V3 47612917716](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47612917716): main 3164a41e02e381c2558410a1bdc65ccd006b4676의 실제 운영도메인 PASS. 공개 소스 125개 의심 노출 0건, 정책 8개, 배포 일치 41개, 공개 페이지 29개, 링크 78/78. 보고서의 run ID·회차 1·SHA·main push 확인 및 다운로드 ZIP SHA-256/CRC 일치. [복구 증빙대장](RECOVERY-EVIDENCE-20261206.md) 참고. 정상 운영 증거의 범위는 해당 시점·검사 대상이며 복구 승인이나 전체 Pages 배포 기록 확인을 대신하지 않는다.

- [운영 배포 검증 47542744850](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542744850): 41개 배포 파일 원본 일치, 29개 공개 페이지 정상, 78/78 링크·정적 자원 정상, 기존 통합보고 자동시험 8/8 통과.
- [5종 통합 운영점검 47543776802](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543776802): **성공**. 운영 정책 시험 15개·공개 비밀값 검사 시험 11개·운영 보고서 시험 10개 통과. 실 운영 정책 8개 파일 정상, 공개 소스 118개 비밀값 탐지 0건, 배포 파일 41/41, 공개 페이지 29개·링크/자원 78/78 정상. 브랜치 보호 규칙 실제 활성화는 미진행.
- 변경 전 검사 후보 및 운영권한자 적용 절차는 [브랜치 보호 준비서](BRANCH-PROTECTION-READY.md) 참고.
- [4종 통합 운영점검 47543100627](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543100627): **성공**. 공개 소스 115개 비밀값 패턴 탐지 0건, 배포 파일 정합성 41/41, 공개 페이지 29개, 링크·정적 자원 78/78, 보안 계약시험 11개·운영판정 계약시험 9개 통과.
- [브라우저 QA 47543044332](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543044332): **성공**. 공개 화면 150개 조합, CSS 핵심 화면 픽셀 차이 0%, 방문자 동선 12개 그룹, 검색·게시물 회귀 9개 그룹, 공개자료 115개 보안검사 통과.
- [Lighthouse 성능 기준](PERFORMANCE-GATES.md): 메인·연구자료실·문의 실험실 LCP 3회 중앙값 기준, 개별 CrUX 실측과 혼동 금지.
- [성능·접근성 QA 47543100579](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543100579): **성공**. axe 58개 화면·경로 조합 위반 0건, Lighthouse 성능 예산 3개 경로 3/3 PASS. LCP 중앙값 메인 2,252.3ms·연구자료실 1,728.3ms·문의 1,727.7ms(로컬 실험실), 성능 점수 중앙값 각각 99·100·100. 이전 측정과의 편차를 현장 방문자 악화로 단정하지 않는다.
- [CrUX 운영 기준](PUBLIC-CWV-OPERATIONS.md): 기존 모니터링 코드는 구축됐으나 API 키 및 실제 집계 확보는 별도 확인.
- 기존 관리자 MFA 강제, 실제 이메일 알림, 개인정보 온라인 접수, 방문자별 원시 통계 수집은 미활성화 유지.

## 7. 확인 경로

- [OSR GitHub Actions](https://github.com/OSR-KOREA/osr-korea.github.io/actions)
- [OSR 변경이력](../CHANGELOG.md)
- [홈페이지 운영기준](OPERATIONS.md)
- [재난대응 RE:CARE](https://osr-korea.github.io/RECARE/)
