# OSR 업무 인수인계 MASTER — V1.8.0

## 최신 인수인계 기준 (2026-12-08 KST)
- **현행 기준:** [후속 리빌드 운영 기준선](OPERATIONS-BASELINE-20261208.md). PR #39 병합 23713dc, 운영 배포 검사 47997656699 성공. 메인 화면 언론보도 전용 배치 및 실적 관리·백업 검토 기능 반영. 최신 main과 열린 PR 및 해당 SHA의 검사 결과부터 확인한다.
- 완료된 개발을 다시 시작하지 않는다. 잔여 핵심은 실계정 수용시험, 운영 승인 및 수동 검증이다. RE:CARE 모의훈련 전용, 기존 비활성 설정 및 무료 운영 범위 유지.

## 2026-12-06 KST 기준 (이력)
- **현행 기술 기준과 다음 착수 지점:** [V1.8.0 운영 안정화 기준선](OPERATIONS-BASELINE-V1.8.0.md). PR #16까지 병합된 소스 SHA 9136d7a, 실제 운영점검 증빙 SHA 3164a41을 구분한다.
- 작업 재개 시 해당 OSR 저장소의 main 최신 SHA와 열린 PR을 확인한 후, 모든 필수 검증 통과 → 병합 → 동일 SHA 운영 도메인 검사 → 아티팩트 확인 순으로 진행한다. 아래 이전 기준은 이력이며 이미 종료한 작업을 다시 착수하지 않는다.
- 이번 안정화는 공개 사이트 및 읽기 전용 복구 증빙까지다. Branch Protection, 관리자 MFA, 문의/메일, 개인정보, CrUX 실측, RE:CARE 실서비스는 별도 승인 및 검증 항목이다.
- RE:CARE 별도 저장소 OSR-KOREA/RECARE(모의훈련용) 및 공식 홈페이지 저장소 외 프로젝트는 이 인수인계의 대상이 아니다.

## 2026-12-05 KST 인수인계 기록 (이력)
- 공식 주소 https://osr.co.kr/; OSR main 8044641 이후 검증 문서 갱신. RECARE main ef4af79, 모의훈련 전용.
- CSS 통합 후 Actions 47447011039 성공, 버전 불일치 0, 관리자 9/9 및 검색 6/6 통과. 도메인 Actions 47447042517 성공.
- 최신 성능 및 운영 승인 상태는 [통합 검증 기록](RELEASE-VERIFICATION.md)을 우선한다.
- CSS 원본 변경 시 `python tools/qa-home-css.py --fix` 및 홈페이지 캐시 버전 갱신.
- [관리자 운영](ADMIN-OPERATIONS.md), [정기점검](OPERATIONS-CHECKLIST.md), [RECARE 안전기준](https://github.com/OSR-KOREA/RECARE/blob/main/docs/OPERATION-SAFETY.md).
- 잔여: CSS 통합 후 성능 측정, MFA 등록/로그인, 유출 비밀번호 설정, 파기 정책 승인, 실제 이메일 수신, 수동 접근성, RECARE 실서비스 보안. 기존 기록은 이력으로 보존한다.

---

## V1.5.2 이전 인수인계 이력

## 기준 및 현황
- 목표: 기존 홈페이지 콘텐츠, 로고, 색상, RE:CARE 플랫폼을 보존하면서 V1.5.2 최종 안정화.
- 홈페이지: OSR-KOREA/osr-korea.github.io (main), https://osr-korea.github.io/
- RE:CARE: OSR-KOREA/RECARE (main), https://osr-korea.github.io/RECARE/
- 이전 작업 기준: da149def4b499824290dc212fa6d664cf6f37459. 해당 Pages 배포 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47127289235
- RE:CARE 현재 배포 버전 V1.2.1, 기준 커밋 6ee3318f6db4b79ea988ea251bbc3a5f39935897. 이전 V1.2 기준 7a41e757c8cd1b9ae7b1f0b99f3359c531ed7ca2.
- 브라우저 QA 실패: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47127294783. Ubuntu 26.04에서 Playwright 1.51.0 Chromium 의존성 설치 실패로 화면 검사 미실행.
- 환경 수정 커밋: cd25e953b8bc402d0c90ffc24e7010b6aecf2b90, 161cb022d66dfa9cf965006320b2350c712d2db4. Ubuntu 24.04 / Python 3.12 고정 및 브라우저 QA 트리거 보완. 새 Actions에서 기본 품질검증 및 16페이지 브라우저 QA 모두 성공.
- 상태: QA PENDING. 최종 안정화 확정 전.

## 14개 과업 대장
| ID | 과업 | 우선 | 확인 상태 및 잔여 작업 |
|---|---|---|---|
| 01 | 전체 명칭·문구 통일 | P0 | PARTIAL: 16개 소스 제목·하단 확인, 9개 H1 수정; 본문 용어 세부 검토 필요 |
| 02 | Footer 정보체계 | P1 | PARTIAL: 16개 공통 하단 요소 검증; 주소·연락처 등 공개 승인 필요 |
| 03 | 카카오톡 공유 이미지 | P1 | PARTIAL: 15개 공개 페이지 OG 및 1200×630 PNG 확인; 카카오톡 앱 미검증 |
| 04 | 행사 실적 분류·등록 | P1 | PARTIAL: 날짜·중복·비정상 링크 검증 및 가상 행사 필터 시험 통과; 승인 행사 등록 대기 |
| 05 | 운영진 프로필 | P1 | PARTIAL: 운영진 5명 목록·소장 상세 경로 존재; 나머지 프로필 및 공개 근거 확인 |
| 06 | 연구자료실 | P1 | QA PENDING: 자료실과 등록 기준 존재; 상세정보·원문·권리 확인 |
| 07 | 콘텐츠 이용 안내 | P1 | QA PENDING: usage 페이지 존재; 안내문 권리 검토 |
| 08 | 링크·이미지 | P0 | PARTIAL: 정적 16페이지 및 브라우저 80회 통과; 실제 공개 15페이지·동일 도메인 URL 30개 확인; 외부 링크 개별 확인 필요 |
| 09 | 반응형 | P0 | PARTIAL: Chromium 16페이지 × 5개 너비(80검사), 오류 0건; 공개 사이트 3개 너비 주요 페이지 통과; 실기기 미검증 |
| 10 | 접근성·성능 | P2 | PARTIAL: axe 33회 확정 위반 0건·명도 대비 수동 확인 7회; 공개 성능 5페이지 LCP 0.468–0.732초, 관측 CLS 0; 실기기·수동·실사용자 미검증 |
| 11 | 404 및 복귀 | P0 | COMPLETE: 공개 미존재 URL HTTP 404 및 홈페이지 복귀 브라우저 시험 통과 |
| 12 | 검색엔진·사이트맵 | P2 | PARTIAL: 공개 robots.txt, 15개 사이트맵 URL·canonical·OG 확인; 검색엔진 소유권·제출 확인 필요 |
| 13 | 보안·개인정보 | P0 | PARTIAL: 접근 가능한 이력의 텍스트 객체 OSR 152개·RE:CARE 6개, 5개 인증정보 패턴 검출 0건; 바이너리 3개 제외, 개인정보·권한·서비스 보안 별도 검증 |
| 14 | 버전·유지관리 | P2 | PARTIAL: 운영·QA·인수인계 정본 및 자동 검증 현행화; 잔여 검증 후 버전 확정 |

## 다음 착수 지점
1. 최신 main 커밋·배포·Actions 상태 확인 후 이미 통과한 자동 QA를 승계한다.
2. P0 잔여: RE:CARE V1.2.1 실제 반영 및 공개 16회 통과 확인 완료; 수정된 원본 기능 11/11 통과; 별도 관리자 메뉴 100회 검증 결과 확인, 실제 개인정보·권한·외부 서비스 보안 검토, 외부 링크 확인.
3. 콘텐츠: 공개 승인된 주소·연락처·운영진 상세정보·행사·연구자료 원문과 권리 확인 후 등록. 미확인 사실은 게시하지 않는다.
4. 품질: 명도 대비 미확정 7회 수동 확인·스크린리더·실기기, 실제 사용자 성능, 카카오톡 앱 공유, 검색엔진 소유권·사이트맵 제출.
5. 완료 기준 충족 후 V1.5.2 최종 판정 및 정본 갱신.

운영 기준 정본: [OPERATIONS.md](OPERATIONS.md). 콘텐츠 기준: [CONTENT-STANDARD.md](CONTENT-STANDARD.md). 품질 기준: [QA-V1.5.2.md](QA-V1.5.2.md). 확인되지 않은 정보를 게시하지 않으며 실제 개인정보 입력·저장은 RE:CARE 실서비스 보안 검증 전 금지한다.

## 2026-12-04 KST 자동 QA 결과
- 기본 품질검증 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134452297 — 정적 13페이지, 5개 화면 너비, 공지·의견 기능, 화면 캡처 저장.
- 확대 브라우저 QA 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134443245 — 16페이지 × 5개 너비 = 80건, errors=[] (Chromium 로컬 HTTP 테스트).
- 인수인계 최초 등록 커밋 333ff81855e464dbb7cb3c619eabbec79cd64f90의 Pages 배포 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134687065.
- 실제 공개 사이트·실기기·카카오톡 공유·검색엔진 소유권 및 제출·성능 측정·전체 보안 이력·RE:CARE 기능 회귀는 추가 검증 필요. 버전 판정 QA PENDING 유지.

## 2026-12-04 KST 후속 리빌드 결과
- 실제 변경 커밋 e6d06b95b26773ea9d7a9eea86a52f1496f5567c: H1 누락 9개 페이지, 행사 데이터 방어, 공개 배포 및 이력 보안 QA 신설. 행사 데이터·로고·연구자료·RE:CARE 저장소 보존.
- Pages 배포 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135972948
- 정적 16페이지, 5개 너비, 가상 행사/공지/의견 테스트 통과: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975608
- 확대 Chromium 80검사, errors=[]: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975520
- 공개 HTTPS 15페이지·동일 도메인 URL 30개·PNG 1200×630·404 및 복귀·3개 너비 주요 페이지·RE:CARE 로딩 통과. 이력 텍스트 패턴 검사 OSR 152개(바이너리/대용량 3개 제외), RE:CARE 6개, 검출 0건: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47135975577
- RE:CARE는 화면 로딩만 확인. 실제 데이터 입력 및 전송 없음. 전체 보안감사·실기기·카카오톡 앱·검색엔진 등록·정밀 접근성 및 성능 검증은 미완료. QA PENDING 유지.

## 2026-12-04 KST 정밀검증 및 회귀 결과
- [정밀검증 상세보고](QA-DEEP-V1.5.2.md): 접근성 33회 확정 위반 0건/수동 확인 7회, 공개 성능 5페이지 LCP 0.468–0.732초·관측 CLS 0.
- RE:CARE V1.2 원본 고정 격리 기능검증 10/11 통과. 관리자 모바일 표 넘침 4개 화면에서 320/390px 기준 8건. 25개 화면×4규격 원본 92/100, CSS 후보 100/100 통과. 후보는 운영본 미반영.
- 정밀검증 커밋 b87cfd5, 레이아웃 진단 커밋 c62c2b6. RE:CARE 원본 유지. QA PENDING.
- 정밀 검증 실행: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47137674663
- 레이아웃 원인 및 후보 비교: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47138206073

## 2026-12-04 KST RE:CARE V1.2.1 패치 실제 반영
- 최초 커밋 bcca826에서 인쇄용 스타일에 CSS 삽입 오류 발생. 실제 회귀검증에서 기존 8건의 넘침이 재현되어 불합격 처리. 수정 커밋 6ee3318에서 실제 head의 style 끝에 CSS를 한 번만 적용하고 인쇄 코드를 복원했다. Readback으로 기존 V1.2와 비교하여 추가 CSS 및 표시용 버전 문자열 외에는 동일함을 확인. 기존 저장 키 osr.recare.training.v1.2 유지.
- OSR 프로젝트 소개의 버전 표기 V1.2.1 동기화(1c2b220), 기존 정적·기능 및 브라우저 QA 성공.
- 수정된 RE:CARE 공개 HTTPS 200, 원본 HTML 바이트 일치, 실제 V1.2.1 표기 확인. 문제 화면 4개 × 4개 너비 16회 통과, JS 오류 0건. SHA256: 4bacc459a25e4c5f3634a8eb75e67dbc26ab0fcdf25182f69bfd26666704e4cc.
- OSR 재검사: axe 33회 위반 0건/명도 대비 미확정 7회, 주요 5페이지 LCP 0.460–0.736초/관측 CLS 0. 실험실 측정 조건은 이전과 동일.
- 수정된 실제 원본의 기능 11/11 통과(관리자 메뉴 390px 순회 포함). 4개 너비 전체 관리자 메뉴 100개 별도 검증은 실행환경 설치 중으로 결과 미확정. 후보 CSS의 통과만으로 실제 원본을 통과 처리하지 않는다. 전체 프로젝트 QA PENDING. 모의훈련 전용, 실제 개인정보 입력 금지.
- RE:CARE 최종 패치: https://github.com/OSR-KOREA/RECARE/commit/6ee3318f6db4b79ea988ea251bbc3a5f39935897
- RE:CARE Pages 성공: https://github.com/OSR-KOREA/RECARE/actions/runs/47139692570
- 공개 배포 검증 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47139764021
- 전체 기능 재검증: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47139764189
- 전체 관리자 반응형 재검증: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47139764636
