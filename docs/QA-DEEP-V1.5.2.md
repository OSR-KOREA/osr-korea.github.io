# OSR V1.5.2 / RE:CARE V1.2 정밀검증 결과
기준일: 2026-12-04 KST. 홈페이지 검증 스크립트 커밋 b87cfd5a0346e3f5feaace9047946ea3e65332e9. RE:CARE 대상 원본 7a41e757c8cd1b9ae7b1f0b99f3359c531ed7ca2. 원본 및 배포 플랫폼 변경 없음. 후보 CSS는 독립 브라우저에만 주입함.

## 1. 웹 접근성
axe-core 4.10.3 WCAG 2.0/2.1 A/AA 및 2.2 AA 관련 자동규칙, Chromium. 16페이지 × 390/1440px + 모바일 홈 메뉴 펼침 = 33회. 확정 위반 0건. color-contrast 미확정 7회: 홈(390px 초기/메뉴 및 1440px), 프로젝트(390/1440px), 소통·협력(390/1440px). 규칙 미확정은 위반 0건과 구분. 스크린리더·수동 명도 대비·실기기·전체 WCAG 준수 미확정.

## 2. 공개 홈페이지 성능
390×844px, 4배 CPU 감속, 지연 150ms, 다운로드 1.6Mbps, 캐시 비활성, load 후 2.5초 관측. 홈 3회 중앙값, 나머지 각 1회. Chromium 실험실 측정이며 Lighthouse 점수나 실제 사용자 CrUX/INP가 아님. CLS는 관측된 이동 합계, 장기 작업 초과시간은 Lighthouse TBT가 아님.
| 페이지 | 횟수 | TTFB(ms) | FCP(ms) | LCP(ms) | 관측 CLS | load(ms) | 장기 작업 초과(ms) | 요청 수 | 전송량(bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 홈 | 3 | 32 | 592 | 592 | 0 | 598 | 53 | 7 | 89979 |
| 소장 프로필 | 1 | 113 | 568 | 588 | 0 | 638 | 72 | 7 | 63719 |
| 연구자료실 | 1 | 113 | 564 | 564 | 0 | 604 | 57 | 10 | 60991 |
| 행사 실적 | 1 | 106 | 468 | 468 | 0 | 575 | 29 | 7 | 87543 |
| 공지사항 | 1 | 137 | 512 | 732 | 0 | 612 | 3 | 9 | 89935 |
실험 범위에서는 양호. 원본 이미지 제거 또는 디자인 축소를 정당화할 성능 문제는 검출되지 않음.

## 3. RE:CARE 기능 회귀
격리 Chromium 세션, 로컬 HTTP, 실제 localStorage/sessionStorage, 외부 네트워크 차단, 가상 자료만 사용. UI 시험과 직접 함수/상태 불변조건 시험 혼합.
| 시나리오 | 결과 |
|---|---|
| 가족 2명/반려동물 1마리 등록·초안 복원·재접속 | PASS |
| 이재민 5개 메뉴·고대비·큰 글씨 | PASS |
| 이전 버전 저장키 이전·원본 키 보존 | PASS |
| 기존 요청 1:1 연결 및 중복 방지 | PASS |
| 대기열 호출·시작·완료 및 부정 전환 차단 | PASS |
| 보호자 동시 호출 충돌 차단 | PASS |
| 취소 및 완료 분리 | PASS |
| 키트 재고/공간 정원 | PASS |
| 재대피 시작·확인·종료 | PASS |
| JSON 내보내기·복원 및 CSV 내보내기 | PASS |
| 관리자 메뉴 390px 순회 | FAIL: residents |
10/11 통과. 실패 항목에 따른 전체 워크플로 실패는 정상적인 검증 결과임.

## 4. 관리자 반응형 원인 분석
25개 메뉴 × 320/390/768/1440px = 각 변형 100회. 원본 92통과/8실패, 후보 100통과/0실패. 320/390px에서 이재민 관리 문서 너비 853px, 상담·지원기록 및 보고 화면 문서 너비 599px. 표가 최소 콘텐츠 너비를 확장하여 모바일 레이아웃 전체를 넓힘. 표 자체의 내부 가로 스크롤은 의도적으로 보존.
검증된 후보(미배포):
```css
@media(max-width:700px){
  .layout{grid-template-columns:minmax(0,1fr)}
  .layout>*{min-width:0;max-width:100%}
  .card,.formgrid>*,.tablewrap{min-width:0;max-width:100%}
  .tablewrap{overflow-x:auto}
}
```
후속: RE:CARE 저장소에서 위 후보를 적용할지 결정 후 기존 기능 11개 및 100개 레이아웃 재검증과 실제 Pages 배포를 별도 수행. 후보 적용 상태를 운영본 통과로 간주하지 않음.

## 5. 잔여 검증
실기기/스크린리더, 수동 명도 대비, 실사용자 성능, 실제 NFC 및 카메라 QR, 다중 기기/서버 인증/권한/감사/개인정보 보호, 대규모 데이터 및 모든 기능 전수 회귀는 미검증. RE:CARE는 모의훈련 전용 유지. 실제 개인정보 입력 금지. 홈페이지 최종 상태 QA PENDING.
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
