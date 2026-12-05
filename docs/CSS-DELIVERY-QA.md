# OSR V1.8.0 — CSS 전달 구조 최적화 검증

기준일: 2026-12-05 (KST)
운영 서비스: https://osr.co.kr/
범위: 공개 방문자 화면만 변경. 관리자 권한·Supabase RLS·RE:CARE·개인정보 처리 기능 변경 없음.

## 변경 목적
기존 Lighthouse 실험에서 홈페이지 `home-bundle.css` 렌더 차단 지연 약 451ms, 연구자료실·문의 페이지 공통 CSS 여러 개의 렌더 차단 구간이 확인되었다. 다운로드 대역폭을 무작정 줄이기보다는, 동일 CSS 규칙과 동일 cascade 순서를 보존하며 요청 개수를 축소하는 저위험 개선을 우선한다.

## 실제 변경
| 페이지 | 이전 외부 CSS 수 | 변경 후 외부 CSS 수 | 방식 |
|---|---:|---:|---|
| 문의 `/contact/` | 5 | 1 | `assets/inner-bundle.css` |
| 통합검색 `/search/` | 5 | 1 | 동일 |
| 게시물 상세 `/post/` | 5 | 1 | 동일 |
| FAQ `/faq/` | 5 | 1 | 동일 |
| 개인정보 안내 `/privacy/` | 5 | 1 | 동일 |
| 연구자료실 `/library/` | 4 | 2 | `site.css`와 `assets/library-tail-bundle.css` |

- 일반 내부 페이지 통합 번들 원본 순서: `site.css` → `site-common.css` → `site-final.css` → `cms/cms.css` → `portal/portal.css`.
- 연구자료실은 `site.css` 다음에 전용 인라인 스타일이 위치한다. 해당 순서를 보존하기 위해 후속 3개 파일만 통합했다.
- 외부 CSS 원본, 선택자, 선언, 중요도, 미디어쿼리, 전체 페이지용 홈페이지 번들은 변경하지 않았다.
- `tools/qa-inner-css.py`로 번들 바이트 일치 및 여섯 화면의 CSS 링크 순서를 점검한다. `--fix`는 CSS 번들만 재생성하고 HTML은 자동 수정하지 않는다.
- `.github/workflows/osr-browser-qa.yml`에 QA 명령을 필수 통과 단계로 추가.

## 수용 기준
1. CSS 원본과 번들 파일의 생성 규칙이 완전히 일치해야 한다.
2. 연구자료실 인라인 CSS가 `site.css`와 후속 번들 사이에 유지되어야 한다.
3. 29개 사이트맵 페이지 × 5종 화면폭의 기존 브라우저 QA, 연구자료실/통합검색 기능 및 방문자 동선·게시물 회귀시험이 통과해야 한다.
4. 대표 화면 Lighthouse, WCAG axe, 운영 도메인의 배포 바이트/링크 검사를 재실행한다.
5. 성능 점수 상승은 **측정 결과로만** 판단한다. HTTP 요청 수 감소만으로 LCP 개선이나 운영 실측 향상을 단정하지 않는다.

## 기초 비교(변경 이전)
- Actions 47469023596 성공: 공개 사이트맵 29개 × 2개 너비 = 58개 axe 감사, 확정 위반 0건.
- Lighthouse 3회(로컬 테스트 서버): 메인 94/94/96, 연구자료실 99/99/99, 문의 100/100/100.
- 이번 변경은 메인 스타일 번들에는 영향을 주지 않는다. 메인 렌더 차단 CSS와 LCP는 별도 후속 최적화 검토 대상.

## 운영 승인 보류
- 관리자 MFA 강제, 개인정보 온라인 접수, 실 이메일 송수신은 미변경.
- Supabase 실제 게시물 접근권한/RLS 검증과 개인정보 파기는 CSS 변경과 별개 승인 및 실환경 검증이 필요.

## 실제 회귀 및 배포 검증 결과
- [Actions 47470355458](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47470355458) **성공**: 브라우저 150/150, 관리자 인증 모의시험, 연구자료실·검색, 방문자 동선 12그룹, 검색·게시물 회귀 9그룹, 신규 CSS 일치·순서 검사 통과.
- [Actions 47470355422](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47470355422) **성공**: 포털 기능·도메인·SEO 검사 통과.
- [Actions 47470532943](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47470532943) **성공**: 실제 `https://osr.co.kr/` 원본 바이트 일치 36/36(신규 CSS 2개 포함), 공개·기능 경로 내부 링크/정적 자원 76/76, 공개 29개 페이지, HTTPS·OG·404·RE:CARE 진입점 확인.
- Lighthouse 3회 재측정(로컬): 메인 성능 96·94·94, 연구자료실 100·100·100, 문의 100·100·100. 연구자료실 LCP 중앙값은 변경 전 약 1,729ms에서 약 1,655ms로 감소(약 73ms). 58개 공개 페이지/화면 조합 axe 위반 0건. 이 수치는 [Actions 47470355453](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47470355453)에서 측정 완료된 작업 로그 기준이며, 해당 워크플로는 **후속 커밋으로 최종 cancelled** 처리되었다. 최신 전체 워크플로의 성공 판정은 별도로 확인해야 한다.
- 주의: 로컬 Lighthouse 값은 운영 사용자 Core Web Vitals(field) 값이 아니며 실행별 변동이 있다. 성능 개선은 요청 수 감소와 연구자료실 실험실 LCP 소폭 개선으로 한정하여 판단한다.
