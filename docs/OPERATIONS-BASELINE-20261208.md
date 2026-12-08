# OSR V1.8.0 후속 리빌드 운영 기준선 — 2026-12-08(KST)

## 1. 판정 범위
공개 홈페이지의 후속 기능 개발 및 운영 배포 확인을 기준으로 한다. 실계정 수용시험, 서버 보안 변경, 개인정보 처리 승인, RE:CARE 실서비스 개통 승인은 포함하지 않는다. 이후 변경은 새 main SHA 및 실행 결과로 다시 검증한다.

| 구분 | 기준점 및 확인 결과 |
|---|---|
| 홈페이지 소스 | [main 23713dc](https://github.com/OSR-KOREA/osr-korea.github.io/commit/23713dc3be14e257522dacf31f1a9414048c4c61), PR #39 병합 |
| PR #39 | 7종 성공: 워크플로 무결성, 도메인·SEO, 운영정책, 격리 MFA, 홈페이지 품질, 접근성·성능, 브라우저 QA |
| 최신 공개 운영 | [실행 47997656699](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656699) 성공: 운영 정책, 인증정보 패턴, 최신 HTML·정적 자원, HTTPS·사이트맵·OG·404·RE:CARE 연결, 동일 도메인 링크, 상태 보고 |
| 병합 후 추가 QA | [브라우저](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656683), [접근성·성능](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656568), [품질](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656570) 모두 성공. 해당 main push 7종 전부 성공. [도메인·SEO](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656619), [격리 MFA](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656530), [포털](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656643) 성공 |
| RE:CARE | [main ef4af79](https://github.com/OSR-KOREA/RECARE/commit/ef4af798f49070aae9afb548892a040e1d217a63), [별도 QA 47445904492](https://github.com/OSR-KOREA/RECARE/actions/runs/47445904492) 성공; 기존 [기능 12/12 및 axe 10조합 위반 0](https://github.com/OSR-KOREA/RECARE/actions/runs/47445496249) 증적은 해당 실행 시점의 결과 |
| Supabase | 직전 읽기 전용 운영 조회에서 ACTIVE_HEALTHY, 공개 스키마 9개 테이블 모두 RLS 적용, 정책 16개, 보안 경고 1건(유출 비밀번호 검사 비활성), 미사용 인덱스 정보 5건. 설정·행 데이터 변경 없음. 전수 침투시험이나 실계정 검증을 의미하지 않음 |

### 최신 접근성·성능 증적
[실행 47997656568](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47997656568): axe 페이지·화면 조합 58개, 규칙 위반 0건. Lighthouse 로컬 실험실 3회 중앙값, 상한 2,800ms 모두 통과.

| 경로 | LCP(ms) | 성능점수 | CLS |
|---|---:|---:|---:|
| 메인 | 2257.6 | 98 | 0 |
| 연구자료실 | 1728.6 | 100 | 0.0056 |
| 문의 | 1654.1 | 100 | 0 |

실험실 자동 검사이며 실사용자 성능이나 수동 접근성 인증을 대신하지 않는다.

## 2. 후속 개발 산출물
- 홈페이지 메인 금강산 세존봉 대표 사진 유지. 현장사진은 분야별·연혁 콘텐츠로 분산. 공개 실적 그래프는 주요 메뉴 아래에 배치하고 연도/주제 선택을 가로 배치한다.
- 공개 정제 실적 2019–2026년 616개, 인원 기재값 17,624명, 미기재 38개, 주제 6개. 기준일 2026-12-06. 원자료 711개/18,187명은 별도 참고 집계이며 순인원 또는 연구소 단독 개최를 의미하지 않는다.
- [PR #30](https://github.com/OSR-KOREA/osr-korea.github.io/pull/30) 배치, [#31](https://github.com/OSR-KOREA/osr-korea.github.io/pull/31) 공식 행사 소식과 실적 조회 분리, [#32](https://github.com/OSR-KOREA/osr-korea.github.io/pull/32) 자동 집계·갱신, [#33](https://github.com/OSR-KOREA/osr-korea.github.io/pull/33) 신규 연도 조회 및 검색, [#34](https://github.com/OSR-KOREA/osr-korea.github.io/pull/34) 연도 그래프/연혁 확장, [#35](https://github.com/OSR-KOREA/osr-korea.github.io/pull/35) 변경 검토, [#36](https://github.com/OSR-KOREA/osr-korea.github.io/pull/36) 관리자 변경 후보, [#37](https://github.com/OSR-KOREA/osr-korea.github.io/pull/37) 메인 소식의 언론보도 전용 배치, [#38](https://github.com/OSR-KOREA/osr-korea.github.io/pull/38) 로컬 백업·복구 검토, [#39](https://github.com/OSR-KOREA/osr-korea.github.io/pull/39) 관리자 백업·복구 비교 병합.
- 관리자 화면은 공개 자료 변경 요청 파일 및 백업 파일을 로컬에서 생성한다. 실제 데이터 반영은 별도 승인 PR에서 수행하며 서버 저장, 자동 승인, 자동 복구는 제공하지 않는다.
- 신규 연도 확장은 검증된 데이터에만 적용한다. 2027년 시험 데이터는 격리 fixture이며 실제 실적이 아니다.

## 3. 일상 운영 절차
| 상황 | 수행 절차 | 종료 확인 |
|---|---|---|
| 공개 게시물 등록 | 공개 근거/권리 검토 → 관리자 초안 → 담당 승인 → 게시 | 개별 URL, 공개 화면, 출처 확인 |
| 공개 실적 변경 | 변경 전 백업 → 관리자 후보 JSON → 로컬 검증 → 담당 승인 → 작업 브랜치 JSON/HTML 갱신 | PR 전수 검사, 병합, 동일 SHA 운영 검사, 변경 후 백업 |
| 신규 연도 추가 | 자료 기준일/분류/원자료 범위 검토 → 위 변경 절차 | 그래프·조회·검색·연혁·대표 사례 확인 |
| 자료 복구 | 현재 백업 → 대상 백업 무결성 및 영향 비교 → 공개 적정성 재검토 → 승인 PR | 현재 및 대상 SHA와 승인 기록, 운영 검증 |
| 접속 장애 | DNS/HTTPS/Pages/최신 자원 비교, 외부 시스템 분리 | 마지막 정상 기준 또는 수정 SHA에서 운영검사 PASS |
| 인증 장애 | Supabase 상태, 관리자 역할, 세션, MFA 설정 확인 | 실계정 확인, 권한 우회 또는 RLS 해제 금지 |
| 개인정보 사고 의심 | 접근 제한, 운영책임자 보고, 보호된 증적 보존 | 승인된 사고 대응 절차 수행; 공개 저장소에 개인정보 복사 금지 |
| RE:CARE 훈련 | 별도 브라우저 프로필, 가상 데이터, 필요 시 훈련 백업 | 등록·지원·자원·복원·정리 확인 |

## 4. 운영 승인 전 잔여 항목
| 우선 | 항목 | 현재 상태 | 완료 증적 |
|---|---|---|---|
| P0 | 최고관리자/editor 실계정 수용시험 | 미실시 | 별도 승인 계정으로 로그인, 역할별 메뉴, 후보 저장·백업 비교, 로그아웃; 실제 데이터 미변경 |
| P0 | MFA | 설정 false, 격리 검증 성공 | 실제 기기 등록·재로그인·예비 인증/복구 절차 확인 후 승인 |
| P0 | 문의/메일·통계·Turnstile·자동 파기 | 미활성 또는 별도 승인 | 운영 설정·실제 수신·개인정보 처리 근거·비용 확인 후 개별 활성화 |
| P0 | RE:CARE 실서비스 | 미구축 | 인증·인가, 데이터 격리, 수집 최소화, 안전한 중앙 저장·동기화, 보유기간, 사고 대응 및 별도 운영 승인 |
| P1 | GitHub 병합 보호 | 승인 대기 | 이슈 #3 검토 후 설정 및 차단 시험 |
| P1 | 유출 비밀번호 검사 | 비활성 경고 | 현재 요금제 및 비용 조건 확인, 유료 변경 없이 가능한 보완책 우선 |
| P1 | 실사용자·수동 검증 | 미실시 | 실기기, 키보드/스크린리더, 공유 앱, 검색엔진 제출, 실제 성능 |
| P2 | 미사용 인덱스 | 정보 5건 | 운영량 축적 후 재평가; 임의 삭제 금지 |

공개 홈페이지 후속 기능의 기술적 개발 및 운영 배포 확인과 전체 보안/운영 승인을 구분한다. 위 잔여 항목의 미검증 상태를 완료로 표시하지 않는다. 실제 비밀번호, 인증 토큰, 개인별 계정 목록, 내부 승인 증빙, 비공개 원자료는 이 문서나 공개 이슈에 기록하지 않는다.

## 5. 정본 및 증적
- [관리자 운영 매뉴얼](ADMIN-OPERATIONS.md) · [정기점검표](OPERATIONS-CHECKLIST.md) · [운영기준](OPERATIONS.md) · [복구](ROLLBACK-READINESS.md).
- [기존 V1.8.0 기준선](OPERATIONS-BASELINE-V1.8.0.md)과 [통합 검증 기록](RELEASE-VERIFICATION.md)은 이전 증적으로 보존한다.
- [RE:CARE 안전 기준](https://github.com/OSR-KOREA/RECARE/blob/main/docs/OPERATION-SAFETY.md).
- 담당자는 실제 승인 및 점검 결과를 보호된 업무 공간에 날짜·역할·결과·증적·조치기한으로 관리한다.
