# OSR V1.8.0 메인 Critical CSS 전달 방식 최적화 검증

기준일: 2026-12-05 (KST)
대상: https://osr.co.kr/ 메인 공개 화면. RE:CARE·Supabase·관리자 권한 및 실제 게시물 데이터 변경 없음.

## 변경 내용 및 효과 가설
- 기존 첫 렌더링 필수 외부 CSS: `assets/home-bundle.css` 62,515바이트, 소스 6개를 결합한 단일 외부 CSS로 렌더 차단.
- 변경 후: `assets/home-critical.css` 22,901바이트(규칙 285개 선택 / 500개 제외)를 `index.html` 헤드에 인라인하여 즉시 첫 화면 스타일 제공. 기존 전체 번들은 동일한 URL·바이트를 유지하면서 preload + `media="print"`/onload로 비차단 로딩.
- 원래의 헤더·히어로·메뉴·기능·텍스트·사진 원본 및 CSS 규칙을 수정하지 않았다. 최초 페인트에 필요한 스타일만 자동 선별하고 완전한 CSS는 후속으로 적용하는 **전달 방식의 변경**이다.
- JavaScript 비활성화 환경을 위한 `noscript` 일반 stylesheet fallback 유지. 기능 오작동 시 원래 `<link rel="stylesheet" href="/assets/home-bundle.css?v=20261205a">` 한 줄로 복원 가능.
- 전체 HTML의 크기는 약 12,386자 → 35,548자 증가. critical CSS를 별도 네트워크에서 받지 않고 HTML에 포함한 것이므로, 최초 페이지 전송 총량·압축률을 따로 측정해야 한다. 바이트 수만으로 LCP 개선을 확정하지 않는다.

## 자동 생성 및 드리프트 방지
- `tools/build-home-critical.py`: BeautifulSoup·SoupSieve·tinycss2를 통해 실제 메인 HTML의 헤더·히어로·메뉴 등 핵심 DOM과 매칭되는 CSS만 순서를 보존하며 추출한다.
- `python tools/build-home-critical.py --fix`: `assets/home-critical.css`를 재생성. 소스 스타일 수정 후 `python tools/qa-home-css.py --fix`를 먼저 실행해야 함.
- `.github/workflows/osr-home-critical-build.yml`: 생성 후보만 변경하고 운영 HTML은 자동 수정하지 않는 별도 생성 작업.
- `tools/qa-home-critical-preview.py`: 원본 대조 페이지 생성 후 핵심 CSS만 적용한 첫 화면, 전체 CSS 로딩 완료 후, JavaScript 비활성화 대체 화면을 픽셀 단위 비교. 원본과 실제 운영 방식 모두 지원.
- `.github/workflows/osr-browser-qa.yml`: 생성 일치·스크린샷·중복 번들 요청·150개 공개 화면/5개 폭 및 방문자·관리자 회귀검증 추가.

## 실제 검증 기록
- 사전 시안 QA [47503061148](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503061148) **성공**: 320·390·768·1440px에서 critical-only/전체 CSS 적용 화면 모두 기존 화면과 픽셀 차이 0%, 390px noscript fallback 0% 차이.
- 실제 반영 커밋: [652565d](https://github.com/OSR-KOREA/osr-korea.github.io/commit/652565d7c3b35f7b5148c6fdabc1ef053a5b97ed).
- 실제 운영 도메인 배포 QA [47503313876](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313876) **성공**: 36개 공개 파일 바이트 일치, 공개 경로의 링크·정적 자원 78/78, 29개 사이트맵 경로·404·SEO·RE:CARE 진입점 유지.
- 이전 주요 Lighthouse 메인 3회 참고 기준: [47474008512](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47474008512) 성능 98·98·98, LCP 약 2.403초, CLS 0. 이는 **반응형 이미지 개선 후·Critical CSS 도입 전**의 값.
- 변경 후 접근성·성능 [47503313924](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313924) 및 브라우저 [47503313992](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313992) 전수 검증 **모두 성공**.

## 수용 기준과 운영 유의
1. 사전 스크린샷 픽셀 비교의 큰 차이가 없어야 하며 메뉴·키보드·검색·게시물·홈페이지 내부 링크에 회귀가 없어야 한다.
2. 전체 CSS 중복 네트워크 다운로드가 발생하지 않고, JS 비활성화 시 noscript 경로로 동일 디자인을 보여야 한다.
3. axe WCAG 자동검사 위반 0건, 29개 공개 경로·390/1440px = 58개 조합, 브라우저 150개 조합 모두 통과.
4. Lighthouse 메인 페이지 LCP 중앙값·점수의 **이전/이후 측정**을 별도로 비교. Lighthouse 실험실 값은 실제 방문자 Core Web Vitals와 구분한다.
5. 생성 CSS와 운영 HTML이 일치하지 않으면 배포 전 QA에서 차단한다. 사용자 문의·개인정보 접수·관리자 MFA는 이 CSS 개선의 적용 범위가 아니다.

## 최종 성능 수용 검증 (GitHub Actions 실험실 측정)
- **Lighthouse 메인 성능 점수 3회**: 이전 98·98·98 → 변경 후 **100·99·100**.
- **LCP 측정값(3회)**: 이전 2402.848 / 2402.819 / 2405.058ms → 변경 후 1803.409 / 1951.264 / 1803.428ms. 중앙값 **2402.848 → 1803.428ms**, 약 **599.420ms(24.9%) 단축**.
- **메인 render-blocking CSS 경고**: 이전 `home-bundle.css` 약 451~453ms → Lighthouse `renderBlocking: []` (**0건**). CLS는 이전·이후 **0**.
- **대표 화면 Lighthouse 접근성·모범사례·SEO**: 메인·자료실·문의 페이지 모두 **100점**, 연구자료실·문의 성능도 각 3회 **100점**.
- **axe 자동검사**: 공개 사이트맵 29개 경로 × 390/1440px = **58개 조합**, 위반 0건.
- **최종 브라우저 QA 47503313992**: 150개 화면 조합, 기능·로그인 권한 모의시험, 방문자 동선 12그룹, 검색·상세 9그룹, 핵심 CSS 생성 일치·화면 픽셀 비교·CSS 중복 다운로드 없는지 확인 **전체 통과**.
- **픽셀 기준선 일치**: 320/390/768/1440px critical-only 및 full-load, 390px noscript에서 기존 렌더와 차이 **0%**.
- **운영 도메인 47503313876**: 36개 공개 원본 파일 바이트 일치, 공개 경로 내부 링크·정적 리소스 **78/78** 성공.
- **측정 한계**: Lighthouse는 동일 GitHub Actions 로컬 테스트 서버에서 시뮬레이션한 실험실 수치이며, 실제 사용자별 기기·네트워크·CDN 지연을 대표하지 않는다. RUM/CrUX 등 운영 현장 지표 확인은 별도 과제다.

## 롤백 및 유지관리
- 원본 전체 CSS 파일과 `srcset`·이미지는 미변경. `index.html`의 `<style id="osr-home-critical">…</style>`부터 `<noscript>…</noscript>`까지를 원래 외부 CSS 링크 한 줄로 복원하면 전달 방식이 이전 상태가 된다.
- 원본 CSS 또는 상단 HTML을 수정할 때는 `tools/qa-home-css.py --fix` → `tools/build-home-critical.py --fix` → HTML 핵심 CSS 동기화 → 브라우저 전수 QA 및 Lighthouse 재측정 순서로 검증한다. 현재 CI는 critical CSS·HTML 불일치 시 실패하도록 구성돼 있다.
