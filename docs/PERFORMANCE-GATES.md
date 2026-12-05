# OSR V1.8.0 — 홈페이지 성능관리 판정 및 회귀 방지 기준

작성: 2026-12-06 (KST)
대상: 공개 OSR 홈페이지 https://osr.co.kr/
원칙: 실제 방문자의 익명 집계(CrUX)와 자동 실험실 성능(Lighthouse)은 독립적으로 판단한다.

## 1. 측정·점검 두 단계

| 단계 | 담당 코드/워크플로 | 운영 목적 | 활성화 상태 |
|---|---|---|---|
| 공개 CrUX 실측 | `tools/monitor-public-cwv.py`, `osr-public-cwv.yml` | 28일간 Chrome 방문자 집계에 근거해 LCP/INP/CLS p75 판단 | 코드·주간 일정 배포, Google API 키 등록 여부 미확인 |
| Lighthouse 실험실 | `tools/qa-lighthouse-budget.py`, `osr-quality-baseline.yml` | 소스 변경 후 로딩·레이아웃·접근성 성능의 큰 회귀를 차단 | 기존 3회 측정에 자동 허용기준 추가 |

## 2. CrUX 실측 보고서 판정

- `setup_required`: API 키 연결 필요. 실제 집계 측정이 이루어졌다고 표현하지 않는다.
- `request_error`: Google API 응답 오류. 이전 수치를 현재 수치인 것처럼 표시하지 않는다.
- `insufficient_sample`: CrUX 404 또는 데이터 부족. 성능 0ms/100점으로 처리하지 않는다.
- `partial_data`: 조회 경로·기기 일부 또는 특정 지표 누락. 나머지가 양호해도 전체 양호 판정을 보류한다.
- `needs_attention`: 확인된 LCP p75가 2,500ms 초과, INP 200ms 초과, CLS 0.1 초과 중 하나 이상.
- `good`: 집계 대상 경로·기기 및 각 지표가 모두 제공되고 양호할 때만 표시.
- 실제 집계 시작일·종료일은 CrUX 응답의 `firstDate`, `lastDate` 또는 `endDate`를 호환 처리.
- 실제 방문자 개인·세션·IP·쿠키·원시 이벤트는 수집하지 않는다. RE:CARE와 Supabase 운영 데이터도 미변경.

## 3. Lighthouse 실험실 성능 예산

아래는 현행 빠른 페이지의 엄격한 목표치가 아닌 **심각한 성능 저하를 차단하기 위한 안전선**이다. GitHub Actions 로컬 서버에서 각 페이지를 3회 측정하고 중앙값을 사용한다.

| 평가 항목 | 실패 기준 |
|---|---|
| 각 경로별 LCP 중앙값 | 2,800ms 초과 |
| CLS 중앙값 | 0.1 초과 |
| 성능 점수 중앙값 | 90점 미만 |
| 접근성 점수(최저 실행값) | 95점 미만 |
| SEO 점수(최저 실행값) | 95점 미만 |
| Best Practices 점수(최저 실행값) | 90점 미만 |
| 테스트 데이터 | 3개 경로 × 3회가 모두 있어야 함 |

- 경로: `/`, `/library/`, `/contact/`.
- 단일 실행의 일시적 튐은 중앙값으로 완화하지만, 3회 중 다수에서 악화되면 차단한다.
- 부정확하거나 누락된 Lighthouse JSON 파일, 알려지지 않은 URL, 부족한 실험횟수는 성공으로 처리하지 않는다.
- 보고서: GitHub Actions Step Summary에 경로별 LCP/상한/점수/CLS/판정을 기록하고, JSON·Markdown을 기존 `osr-quality-baseline` 아티팩트에 함께 보관한다.
- 실험실 LCP 중앙값이 2,800ms 이하라도 실제 사용자 p75가 2,500ms 이하라는 뜻은 아니다. 실측값이 확보되면 별도로 판단한다.

## 4. 유지관리 흐름

1. CSS·콘텐츠·이미지 변경 전에 현재의 브라우저 및 Lighthouse 기준선을 확인한다.
2. GitHub Actions에서 브라우저 150개 조합·접근성 58개 조합과 Lighthouse 예산을 함께 검증한다.
3. 실패 시 이전 커밋과 성능 자원을 비교한다. 원인 파악 전에는 허용 기준을 임의로 높이지 않는다.
4. CrUX에 실제 집계가 있다면 원인 조사 시 범위·기기·집계기간과 실험실 결과를 교차 확인한다.
5. 기록은 승인된 GitHub 문서와 Actions 아티팩트에 보관하고 원시 방문자 정보를 생성하지 않는다.

참조: [CrUX API](https://developer.chrome.com/docs/crux/api), [Lighthouse CI](https://googlechrome.github.io/lighthouse-ci/docs/configuration.html), [이전 메인 최적화](HOME-CRITICAL-CSS-QA.md), [공개 실측 운영기준](PUBLIC-CWV-OPERATIONS.md).

## 5. 실제 검증 완료 결과 — 2026-12-06(KST)

- [성능·접근성 워크플로 47542225112](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542225112): **성공**.
- Lighthouse 성능 예산 검증의 7개 독립 계약시험 **7/7 통과**, 3개 대표 경로별 예산 검증 **3/3 PASS**.
- 메인 `/`: LCP 중앙값 **1,952.6ms**, 성능 중앙점수 99, CLS 0.
- 연구자료실 `/library/`: LCP 중앙값 **1,726.6ms**, 성능 중앙점수 100, CLS 0.0056.
- 문의 `/contact/`: LCP 중앙값 **1,726.6ms**, 성능 중앙점수 100, CLS 0.
- 공개 사이트맵 29개 경로 × 2개 화면폭 = **58개 조합**, axe 자동 접근성 위반 **0건**.
- 이 수치는 동일 CI 환경의 실험실 기록이며, 전회 LCP와의 작은 차이를 실제 사용자 성능 변화로 해석하지 않는다.
- CrUX 공개 집계 모니터링 검증 [47542160791](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542160791): **16개 계약시험 통과**. API 키 존재나 실제 CrUX 집계값 확보 여부는 별도 확인 사항.
