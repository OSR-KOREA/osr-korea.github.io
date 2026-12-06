# OSR 홈페이지 운영 기준

## 현행 V1.8.0 적용 기준 (2026-12-06 KST)
- 최신 [운영 안정화 기준선](OPERATIONS-BASELINE-V1.8.0.md), [통합 운영점검](OPERATIONS-MONITORING.md), [복구 절차](ROLLBACK-READINESS.md)를 우선 적용한다. 아래 V1.5.2 당시 세부 기록은 이력으로 보존하며 최신 소스/승인 상태와 충돌 시 현행 기준이 우선한다.
- 운영 변경은 별도 브랜치와 PR로 진행하며 필수 4종 및 관련 추가 검사 성공 후 병합한다. 복구도 관리자 승인과 영향 분석 후 별도 PR로 수행하며 강제 푸시·자동 복구 금지.
- 공개 운영 증빙은 실제 운영 도메인 5종 검사와 V3 보고서, SHA·run·attempt 및 아티팩트 정합성으로 확인한다. 소스 시험과 실제 도메인/Pages 증빙을 구분한다.
- 문의·통계·MFA 비활성 운영 정책 및 RE:CARE 모의훈련 상태를 별도 승인 없이 변경하지 않는다. 최신 [인수인계](HANDOVER.md) 참조.

## V1.5.2 운영 기준 이력

## 공지사항
관리자는 notices/notices.json을 GitHub에서 편집하여 승인된 공지만 등록한다. 항목은 id(영문 소문자·숫자·하이픈, 고유), title, category, date(YYYY-MM-DD), body(일반 텍스트), status("published"), pinned(선택), links(선택, {label,href} 배열)로 구성한다. 현재 공개 공지는 0건이다. 편집 후 JSON 유효성, 오탈자, 공개 권한, 링크 확인 후 커밋하고 Pages 배포를 확인한다. **공개 저장소이므로 초안·개인정보·비공개 문서는 절대 넣지 않는다.** 게시물 직접 등록 UI와 별도 로그인은 제공하지 않는다. 상세 링크는 /notices/?id=게시물ID 형태다.

## 공통 관리
site-menu.json이 메뉴 원본이고 tools/sync-menu.mjs가 정적 페이지의 메뉴를 동기화한다. site-common.css가 공통 하위 메뉴·접근성·공지 UI를 관리한다. site.css는 기존 디자인, site-nav.js는 메뉴 동작을 관리한다. 페이지별 고유 CSS와 기존 콘텐츠는 유지한다. 공통 변경 후 스크립트를 실행하고 diff를 검토한다.

## 배포
GitHub main 브랜치, Pages 기존 방식 유지. 기존 행사 데이터(events/events-data.js), 저술 이미지 및 RECARE 별도 저장소를 보존한다. RE:CARE 변경은 승인된 별도 패치 범위에서만 수행한다. CHANGELOG.md에 변경사항을 기록하고 배포 성공과 공개 페이지를 확인한다. 오류 시 GitHub revert로 원복한다.

## 최종 안정화 관리
공통 하단과 정책 안내는 site-final.css 및 각 페이지의 footer를 함께 확인한다. 추가 페이지는 tools/sync-menu.mjs의 대상에 포함한다. docs/CONTENT-STANDARD.md에 따라 행사·운영진·저술 자료를 검토한다. docs/QA-V1.5.2.md와 tools/qa-browser.py로 배포 전후 검증한다. 공식 연락처와 미확인 경력·원문은 승인 후 공개한다. RECARE는 별도 저장소로 관리한다.

## 업무 연속성 및 운영 기준 MASTER
- 이 문서를 홈페이지 운영 기준 정본으로 유지하고, 콘텐츠·QA 기준 문서와 연결한다. 현재 상태 및 다음 착수 지점은 docs/HANDOVER.md에서 관리한다.
- 작업 전 main 최신 커밋 및 배포 상태 확인 → 기존 기능·데이터 보존 → 최소 범위 수정 → 변경 이력 확인 → 소스·브라우저 QA → 실제 배포 검증 → 관리 문서 최신화.
- COMPLETE는 실제 수정, 저장소 반영 및 필요한 검증을 모두 수행한 경우만 사용한다. PARTIAL, QA PENDING, BLOCKED, WAITING, NOT STARTED를 별도로 표시한다.
- V1.5.2 최종 판정은 14개 안정화 과업과 RE:CARE 회귀 확인에 근거한다. 브라우저 검사 미실행·실패는 통과가 아니다.
- 자동 QA는 Ubuntu 24.04 및 Python 3.12로 고정하며 환경 변경 시 Playwright 호환성을 확인한다. 공개 저장소에는 비공개 업무기록·개인정보·인증정보를 넣지 않는다.

## 공개 배포 및 이력 검증
- tools/qa-live.py: 실제 공개 사이트맵 15개 URL·동일 도메인 링크·OG 이미지 실제 규격·HTTP 404 및 복귀·공개 Chromium 화면·RE:CARE 로딩 확인. 실제 사용자 데이터 입력 금지.
- tools/qa-security.py: 접근 가능한 Git 이력의 텍스트 객체에 대해 5종 인증정보 형식 검사, 공개 로그에는 집계만 출력. 이미지·개인정보·권한·외부 서비스 및 삭제된 참조 전부를 검증하지 못하므로 별도 보안 점검 필요.
- Actions의 OSR public deployment and security smoke를 콘텐츠 배포 이후 수동 실행할 수 있다. 홈페이지 배포 완료와 공개 QA 성공은 별도 기록한다.
- 행사 등록 시 고유 ID, 유효한 날짜, 종료일 순서, 공개 승인된 URL을 확인한다. 가상 QA 데이터는 실적 파일에 등록하지 않는다.

## 정밀검증 및 RE:CARE 격리 회귀
- tools/qa-deep.py는 실제 공개 HTTPS에서 axe-core 검사 및 Chromium 성능 실측을 수행한다. 자동 위반·수동 확인·실사용자 지표를 구분한다.
- tools/qa-recare.py는 확인된 RE:CARE 커밋을 격리된 로컬 HTTP에서 실행하며 실제 데이터 없이 등록·저장·업무 상태·정원·재대피·백업 등을 검사한다. tools/qa-recare-layout.py는 원본과 후보 CSS를 브라우저에서 비교한다. 운영 배포와 후보 검증을 구분한다.
- RE:CARE 신규 버전은 검증 대상 커밋을 명시적으로 갱신하고 실제 배포 여부를 확인한다. 상세 결과는 docs/QA-DEEP-V1.5.2.md 참고.

## RE:CARE 배포 검증 기준
- V1.2.1은 저장 키를 유지한 CSS 안정화 패치. 실제 head 적용과 인쇄용 템플릿 보존을 소스에서 확인하고 수정 원본 자체로 회귀를 통과해야 한다.
- tools/qa-recare-public.py에서 실제 공개 HTTPS HTML과 고정 커밋의 바이트 일치, 화면 버전, 오류 발생 화면 재검사를 확인한다. 가상 시드 외 실제 자료 입력 금지.
