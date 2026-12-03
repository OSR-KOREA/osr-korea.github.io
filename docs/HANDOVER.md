# OSR 업무 인수인계 MASTER — V1.5.2

## 기준 및 현황
- 목표: 기존 홈페이지 콘텐츠, 로고, 색상, RE:CARE 플랫폼을 보존하면서 V1.5.2 최종 안정화.
- 홈페이지: OSR-KOREA/osr-korea.github.io (main), https://osr-korea.github.io/
- RE:CARE: OSR-KOREA/RECARE (main), https://osr-korea.github.io/RECARE/
- 이전 작업 기준: da149def4b499824290dc212fa6d664cf6f37459. 해당 Pages 배포 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47127289235
- RE:CARE 확인 당시 기준 커밋: 7a41e757c8cd1b9ae7b1f0b99f3359c531ed7ca2. 이번 작업에서 RE:CARE 저장소를 수정하지 않음.
- 브라우저 QA 실패: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47127294783. Ubuntu 26.04에서 Playwright 1.51.0 Chromium 의존성 설치 실패로 화면 검사 미실행.
- 환경 수정 커밋: cd25e953b8bc402d0c90ffc24e7010b6aecf2b90, 161cb022d66dfa9cf965006320b2350c712d2db4. Ubuntu 24.04 / Python 3.12 고정 및 브라우저 QA 트리거 보완. 새 Actions에서 기본 품질검증 및 16페이지 브라우저 QA 모두 성공.
- 상태: QA PENDING. 최종 안정화 확정 전.

## 14개 과업 대장
| ID | 과업 | 우선 | 확인 상태 및 잔여 작업 |
|---|---|---|---|
| 01 | 전체 명칭·문구 통일 | P0 | PARTIAL: 홈·일부 소스 확인; 전체 일관성 검증 |
| 02 | Footer 정보체계 | P1 | QA PENDING: 공통 하단 구현 확인; 전 페이지·공개 정보 검증 |
| 03 | 카카오톡 공유 이미지 | P1 | QA PENDING: PNG 파일 경로 및 OG 확인; 실제 이미지 규격·접근·앱 공유 확인 |
| 04 | 행사 실적 분류·등록 | P1 | QA PENDING: 행사 페이지·등록 표준 존재; 실제 데이터·검색 및 등록 검증 |
| 05 | 운영진 프로필 | P1 | PARTIAL: 운영진 5명 목록·소장 상세 경로 존재; 나머지 프로필 및 공개 근거 확인 |
| 06 | 연구자료실 | P1 | QA PENDING: 자료실과 등록 기준 존재; 상세정보·원문·권리 확인 |
| 07 | 콘텐츠 이용 안내 | P1 | QA PENDING: usage 페이지 존재; 안내문 권리 검토 |
| 08 | 링크·이미지 | P0 | PARTIAL: 기본 정적 13페이지·16페이지 브라우저 이미지 검사 통과; 외부 링크 및 실제 배포본 추가 검증 |
| 09 | 반응형 | P0 | PARTIAL: Chromium 16페이지 × 5개 너비(80검사), 오류 0건; 실제 기기·공개 배포본 확인 필요 |
| 10 | 접근성·성능 | P2 | QA PENDING: 일부 접근성 구조 존재; 실제 테스트·측정 필요 |
| 11 | 404 및 복귀 | P0 | QA PENDING: 404.html 및 복귀 링크 존재; 실제 오류 URL 검증 |
| 12 | 검색엔진·사이트맵 | P2 | PARTIAL: robots.txt, 15개 URL sitemap.xml 존재; 실 URL 및 소유권·제출 확인 |
| 13 | 보안·개인정보 | P0 | QA PENDING: 공개 저장소 확인; 소스·이력·외부 서비스 검증 필요 |
| 14 | 버전·유지관리 | P2 | PARTIAL: CHANGELOG·운영·콘텐츠·QA 기준 및 README 정비; 최종 검증 후 버전 확정 |

## 다음 착수 지점
1. 최신 main 커밋·Pages 상태를 확인하고 아래 자동 QA 통과 기준을 승계한다.
2. 브라우저 검사가 실제 실행되었는지 확인하고 오류별 최소 수정 및 재검증을 진행한다.
3. 링크·이미지·가로 넘침·404·RE:CARE 회귀 확인을 우선 수행한다.
4. 나머지 과업은 콘텐츠 공개 근거, 권리, 검색 등록 및 성능 측정 등 실제 증거로 판정한다.
5. 수정/커밋/배포/검증 상태를 분리하고 이 문서 및 CHANGELOG를 최신화한다.

운영 기준 정본: [OPERATIONS.md](OPERATIONS.md). 콘텐츠 기준: [CONTENT-STANDARD.md](CONTENT-STANDARD.md). 품질 기준: [QA-V1.5.2.md](QA-V1.5.2.md). 확인되지 않은 정보를 게시하지 않으며 실제 개인정보 입력·저장은 RE:CARE 실서비스 보안 검증 전 금지한다.

## 2026-12-04 KST 자동 QA 결과
- 기본 품질검증 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134452297 — 정적 13페이지, 5개 화면 너비, 공지·의견 기능, 화면 캡처 저장.
- 확대 브라우저 QA 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134443245 — 16페이지 × 5개 너비 = 80건, errors=[] (Chromium 로컬 HTTP 테스트).
- 인수인계 최초 등록 커밋 333ff81855e464dbb7cb3c619eabbec79cd64f90의 Pages 배포 성공: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47134687065.
- 실제 공개 사이트·실기기·카카오톡 공유·검색엔진 소유권 및 제출·성능 측정·전체 보안 이력·RE:CARE 기능 회귀는 추가 검증 필요. 버전 판정 QA PENDING 유지.
