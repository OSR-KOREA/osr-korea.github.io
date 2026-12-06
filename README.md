# OSR 공식 홈페이지 — V1.8.0

한국아웃도어안전연구소 (Korean Outdoor Safety Research, OSR)의 공식 홈페이지 소스 저장소입니다.

- 공식 홈페이지: https://osr.co.kr/
- RE:CARE 모의훈련 플랫폼: https://osr-korea.github.io/RECARE/
- 공식 홈페이지 저장소: OSR-KOREA/osr-korea.github.io, 기본 브랜치 main.
- RE:CARE는 OSR-KOREA/RECARE 별도 저장소에서 관리합니다.

## 운영 및 배포
GitHub Pages 정적 홈페이지. 기존 콘텐츠와 디자인, 공개 승인된 행사·연구자료·프로필을 보존합니다. 확인되지 않은 정보는 등록하지 않습니다. RE:CARE는 가상정보 체험용이며 실제 인증과 중앙 데이터 연동은 미적용 상태로 안내합니다.

## 관리 문서
- [운영 기준](docs/OPERATIONS.md)
- [콘텐츠 등록 기준](docs/CONTENT-STANDARD.md)
- [V1.5.2 검증 기준](docs/QA-V1.5.2.md)
- [업무 인수인계](docs/HANDOVER.md)
- [V1.8.0 운영 안정화 기준선·종료 판정](docs/OPERATIONS-BASELINE-V1.8.0.md)
- [변경 이력](CHANGELOG.md)
- [V1.8.0 CSS 로딩 구조 개선·검증](docs/CSS-DELIVERY-QA.md)
- [메인 히어로 이미지·LCP 최적화](docs/HERO-LCP-QA.md)
- [메인 Critical CSS 전달 구조·검증](docs/HOME-CRITICAL-CSS-QA.md)
- [공개 실측 CWV 모니터링 운영 기준](docs/PUBLIC-CWV-OPERATIONS.md)
- [성능 회귀 방지 및 운영 판정 기준](docs/PERFORMANCE-GATES.md)
- [통합 운영점검·사고 대응 매뉴얼](docs/OPERATIONS-MONITORING.md)
- [브랜치 보호·필수 검사 적용 준비서](docs/BRANCH-PROTECTION-READY.md)
- [비파괴적 복구 영향 분석·수동 승인 지침](docs/ROLLBACK-READINESS.md)
- [복구 후보 증빙대장 및 운영 기준선](docs/RECOVERY-EVIDENCE-20261206.md)
- [GitHub Actions 검증체계 무결성 운영기준](docs/CI-WORKFLOW-INTEGRITY.md)
- [PR 기반 변경 검증·병합 승인 체크리스트](docs/PR-RELEASE-VALIDATION.md)

## 현재 운영 기준 — V1.8.0 (2026-12-06 KST)
- 최신 소스·실제 공개 운영 증빙의 기준 SHA를 구분하고, 안정화 종료 조건과 승인 대기 사항은 [운영 기준선](docs/OPERATIONS-BASELINE-V1.8.0.md)을 우선한다. 아래 과거 실행 기록은 해당 시점의 이력이다.
- **PR 필수 품질검사 후보 4종**: `integrity`(6개 워크플로 YAML 검사·44개 계약시험(PR #16 기준)), `osr-policy-check`, `browser`, `audit`. [도입 PR #6](https://github.com/OSR-KOREA/osr-korea.github.io/pull/6) 4종 모두 성공 후 병합; [고의 누락 PR #7](https://github.com/OSR-KOREA/osr-korea.github.io/pull/7)에서 독립 무결성·운영 정책 검사가 모두 위반을 탐지해 실패, 미병합 종료 및 원상복구. **브랜치 보호의 실제 강제 차단은 별도 관리자 설정 필요.**
- 운영 정책 전용 필수 검사 준비: `OSR operational governance / osr-policy-check`(15개 시험) 및 현장 공개 설정 8개 파일 검사. 모든 PR에서 거부·승인 여부와 관계없이 검사 실행. 브라우저 QA도 모든 PR에서 실행하도록 변경. **브랜치 보호 규칙 자체는 아직 활성화하지 않음**. [운영 정책 Actions](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543854696), [배포 5대 증빙 Actions](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543776802).
- 공개 홈페이지 운영점검을 **월·목 11:31 KST**에 예약 실행하도록 구성. 실제 운영 도메인 41개 정적 파일 바이트 일치, 78/78 링크·자원, 공개 문서·Actions 설정을 포함한 115개 파일 비밀값 패턴 미탐지([Actions 47543100627](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543100627)). GitHub Actions 요약·보고 아티팩트에 PASS/FAIL 근거 기록. PR 브라우저 QA와 공개 비밀값 검사를 추가하였으나 강제 병합 차단은 별도 저장소 설정 필요.
- CrUX 운영 판정(양호·부분 자료·표본 부족·개선 필요)과 Lighthouse 3회 중앙값 성능 예산 추가. [CrUX 16개 계약시험 성공](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542160791), [Lighthouse 7개 계약시험·3개 경로 예산·접근성 58조합 성공](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542225112). 실제 CrUX 집계 API 연결 여부는 미확인.
- 공개 CrUX 실측 모니터링 코드·주간 점검 워크플로 적용(월요일 11:13 KST). 방문자별 수집 없음. **API 키 미설정 시 외부 조회 없음**, API 표본 부족 시 결과를 0점으로 판단하지 않음. 내부 페이지 CSS는 Lighthouse 100점 수준과 캐스케이드 위험을 감안해 미변경. 세부: `docs/PUBLIC-CWV-OPERATIONS.md`.
- 메인 Critical CSS: 기존 62.5KB 외부 번들 대신 상단 22.9KB 스타일을 HTML에 인라인하고 전체 번들은 비차단 로딩. 배포 QA [47503313876](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313876), 브라우저 [47503313992](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313992), 성능·접근성 [47503313924](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313924) 모두 성공. Lighthouse 메인 LCP 2.403→1.803초(약 24.9% 단축), CSS 렌더 차단 경고 0건, 접근성 axe 0/58, 픽셀 변화 0%.
- 공개 홈페이지의 통합검색 분류, 연구자료실 상세정보 딥링크·키보드 접근성, 게시물 상세 장애격리까지 반영.
- 기준 코드 상태 `ea3c074c6adaafc9073b028f116e020cbff93c91`에서 포털 검증 [Actions 47469023616](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47469023616) 성공.
- 접근성·성능 기준선 [Actions 47469023596](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47469023596) 성공: 58개 공개 페이지/화면 조합 axe 위반 0건, Lighthouse 3회 기준 메인 94~96·자료실 99·문의 100.
- 전체 브라우저 및 운영 배포 검증은 `docs/SEARCH-LIBRARY-QA.md`, 공개 방문자 동선과 검색·게시물 장애격리는 `docs/PUBLIC-VISITOR-QA.md`에서 관리.
- 관리자 MFA 강제, 개인정보 온라인 접수 활성화, 실제 메일 송수신은 운영 승인·실계정 검증 전 완료 처리하지 않음.

## 초기 V1.5.2 검증 이력
기준 커밋 da149def4b499824290dc212fa6d664cf6f37459의 Pages 배포는 성공했습니다. 브라우저 QA는 Ubuntu 26.04와 기존 Playwright 설치 호환성 문제로 검사 단계가 실행되지 않았습니다. Ubuntu 24.04/Python 3.12로 고정한 후 [기본 품질검증](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134452297) 및 [확대 브라우저 QA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134443245)가 성공했습니다(16페이지 × 5개 너비, 오류 0건). 실제 공개 배포본 및 잔여 검증은 인수인계서에서 관리합니다. 배포 성공과 최종 QA 완료는 별도로 판정합니다. 검증 결과는 Actions 및 인수인계서에서 확인합니다.

## 후속 안정화 검증 (2026-12-04 KST)
[변경 커밋 e6d06b9](https://github.com/OSR-KOREA/osr-korea.github.io/commit/e6d06b95b26773ea9d7a9eea86a52f1496f5567c)의 [Pages 배포](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135972948), [정적·기능 QA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975608), [80회 브라우저 QA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975520), [공개 사이트 및 이력 패턴 QA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975577)가 성공했습니다. 14개 과업의 잔여 검증은 인수인계서에서 관리합니다. 최종 판정 QA PENDING.

## 정밀 검증 (2026-12-04 KST)
[정밀 검증 보고](docs/QA-DEEP-V1.5.2.md): 접근성 33회 확정 위반 0건/수동 7회, 성능 5페이지 측정 완료. RE:CARE 기능 10/11, 원본 관리자 레이아웃 92/100 및 후보 CSS 100/100(미배포). 최종 QA PENDING.

## RE:CARE V1.2.1 실제 배포
모바일 관리자 표 넘침 패치 적용, [실제 공개 배포본 검증](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47139764021) 성공(HTML 바이트 일치, 문제 화면 16회 통과). 기능 회귀 11/11 통과, 전체 관리자 100회 검증 결과는 인수인계서 참조. 기존 저장 키 유지, 모의훈련 전용.

## V1.6.0 CMS
[연동·운영 기준](docs/CMS-V1.6.0.md). 공개 UI 및 CMS 코드 반영, 별도 OSR Supabase 프로젝트 및 관리자 계정 미연동. 기존 공개 콘텐츠와 CNAME, RE:CARE 유지.

## V1.7.0 문의·소통 준비
온라인 문의 및 이메일 알림 기능은 OSR 전용 서버 연동 후 활성화. [연동 기준](docs/CONTACT-V1.7.0.md).

## V1.7.1
[운영 개시 검증 및 남은 과제](docs/PORTAL-V1.7.1.md).

## 검색엔진 등록
[검색엔진 등록 기준](docs/SEO-REGISTRATION.md). 소유확인 및 실제 색인은 별도 확인.
