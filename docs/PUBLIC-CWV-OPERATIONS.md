# OSR V1.8.0 공개 Core Web Vitals 실측 모니터링 운영 기준

기준일: 2026-12-06(KST)  
대상: https://osr.co.kr/  
정책: 비용을 들이는 서비스나 방문자별 기록 수집을 임의로 활성화하지 않는다.

## 1. 목적 및 측정의 구분

| 구분 | 수단 | 의미 | 현재 |
|---|---|---|---|
| 실험실 성능(Lab) | 기존 GitHub Actions + Lighthouse | 정해진 기기·네트워크 조건의 기술 성능 | 자동검증 운영 |
| 실제 이용자 집계(Field) | Google Chrome UX Report(CrUX) API | 지난 약 28일의 익명화된 Chrome 이용 경험 집계 | 모니터링 코드 설치, API 연결은 별도 |
| 기관 자체 방문기록(RUM) | 홈페이지 방문자별 스크립트·DB | 원시 이벤트, 이용자 환경별 장기 분석 | **미도입·비활성화 유지** |

CrUX는 개별 방문자의 기록을 제공하지 않으며, 공개 집계에 충분한 표본이 없는 도메인·경로는 결과가 없다. 결과가 없다고 속도 0ms 또는 100점으로 간주하지 않는다.

## 2. 감시 범위와 성과판정

- 공개 origin: https://osr.co.kr
- 공개 경로: `/`, `/library/`, `/contact/`
- 기기별 구분: PHONE / DESKTOP. 집계값이 있는 기기에 대해서만 개별 경로를 조회한다.
- Core Web Vitals p75 기준: LCP **2,500ms 이하**, INP **200ms 이하**, CLS **0.1 이하**.
- API에서 원본 집계기간이 반환되는 경우 실제 firstDate / lastDate를 함께 기록한다.
- 구조가 누락된 지표는 `unavailable`, CrUX 404 표본 부족은 `no_data`, 키 미설정은 `not_configured`, API 오류는 `error`로 구분한다.
- 결과 보고에는 별도 `assessment` 운영 판정 제공: `setup_required`(키 필요), `request_error`(API 장애), `insufficient_sample`(표본 부족), `partial_data`(일부 지표만 수집), `needs_attention`(성능 기준 초과), `good`(제공된 모든 대상 양호). **부분 자료를 전체 양호로 판정하지 않는다.**
- 가능한 외부 API 요청은 실행당 최대 **8건**(origin 2 + URL 3종 × 기기 2). origin에 자료가 없으면 필요한 2건만 수행한다.
- 실측 데이터가 확인되면 향후 28일 간격으로 추이를 비교한다. 단일 조회 또는 Lighthouse 점수만으로 실제 사용자 경험 개선을 확정하지 않는다.

## 3. 주간 자동화 및 비용

- 워크플로: [OSR public Core Web Vitals](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-public-cwv.yml)
- 스케줄: 매주 월요일 **11:13 KST**(UTC 02:13), 수동 `workflow_dispatch` 지원.
- Google의 **Chrome UX Report API는 공개 문서상 별도 요금 없이** 제공되며 Google Cloud 프로젝트당 분당 150회 요청 제한. 사용량/제한 변경은 공식 문서 우선.
- 현재 워크플로는 새로운 유료 리소스·DB를 생성하거나 결제 플랜을 변경하지 않는다.
- API 키 미설정 시 **외부 API 호출 0건**, 보고서에 미설정 상태만 출력. 서비스 동작과 이용자에게 영향 없음.
- 결과물: GitHub Actions 실행 요약 + 익명화된 집계 JSON 아티팩트(보관 30일). API 키나 사용자 원시 데이터를 포함하지 않는다.

## 4. 실측 활성화 시 필요한 운영자 작업

1. Google Cloud Console에서 **Chrome UX Report API**를 사용 설정하고 API 키를 생성한다. 프로젝트와 키가 실제 무료 조건에 해당하는지 콘솔에서 확인한다.
2. API 키의 API 제한을 Chrome UX Report API로 설정한다.
3. GitHub 저장소 `OSR-KOREA/osr-korea.github.io` → Settings → Secrets and variables → Actions → New repository secret에 **OSR_CRUX_API_KEY**라는 이름으로 등록한다.
4. GitHub Actions → OSR public Core Web Vitals → Run workflow로 수동 실행한 후 기록의 `data_available` 또는 `no_data`를 확인한다.
5. API 키를 GitHub 공개 소스·문서·채팅에 게시하지 않는다. 관리자 승인 없는 별도의 방문자 분석 도구는 설치하지 않는다.

**설정 여부를 확인하기 전에는 실제 CrUX 값 확보나 모니터링 실측 활성화를 완료로 판정하지 않는다.**

## 5. 내부 페이지 CSS 추가 최적화 판단

최근 운영 기준 [접근성·성능 검증 47503313924](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47503313924)에서 연구자료실과 문의 페이지의 Lighthouse 성능이 각각 3회 모두 **100점**이었다. 연구자료실·문의 페이지 LCP도 약 1.7초대에서 측정되었다(로컬 실험실 기준).

따라서 내부 페이지 CSS를 추가로 비차단 전환하는 작업은 이 단계에서 **운영 반영하지 않는다**. 이유는 기존 캐스케이드와 연구자료실 인라인 스타일 적용 순서의 변경 위험에 비해 확인된 개선 여지가 작기 때문이다. 향후 실제 CrUX LCP p75가 2.5초를 초과하거나 접근성·화면 검증이 악화되면 후보 개발 → 화면 픽셀 동등성 → 전체 브라우저 QA → Lighthouse 비교 순서로 재평가한다.

## 6. 구현 및 검증 근거

- `tools/monitor-public-cwv.py`: 읽기 전용 Google CrUX API 호출, 비밀키 보호, 지표 정규화, 표본 부족 처리
- `tests/test_public_cwv.py`: 키 미설정 시 외부 호출 없음, 개인정보 미수집, API 404·403·파싱, 단말별 조건부 요청 등 계약시험
- CrUX 판정과 날짜 필드 호환성 보강, **16개 계약시험 성공**: [GitHub Actions 47542160791](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47542160791).
- `.github/workflows/osr-public-cwv.yml`: 주간/수동 실행 및 소스 변경 시 자동 오프라인 계약시험
- 참고: [Chrome UX Report API 공식 문서](https://developer.chrome.com/docs/crux/api), [측정항목 설명](https://developer.chrome.com/docs/crux/methodology/metrics)

## 7. 후속 점검·인계

- 우선순위 1: API 키 여부 및 실측 표본 존재 확인(기관 관리자가 직접 비밀키 등록)
- 우선순위 2: 집계가 있을 경우 p75 수치·집계기간·기기별 차이를 월별 기록
- 우선순위 3: LCP/INP/CLS가 나쁜 영역만 우선 선정해 브라우저·접근성 회귀검증을 거친 후 개선
- 운영 승인 전 방문자별 추적, Supabase analytics, 이메일 문의 수집, MFA 강제는 활성화하지 않음
- Lighthouse 실험실 회귀검증의 별도 기준은 [PERFORMANCE-GATES.md](PERFORMANCE-GATES.md)를 참고
