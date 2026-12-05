# OSR 홈페이지 Pull Request 방식 배포 검증 운영기록

기준일: 2026-12-06(KST)  
적용 저장소: `OSR-KOREA/osr-korea.github.io`  
사용 환경: 공개 홈페이지 `https://osr.co.kr/`, 별도 RE:CARE 데모 `https://osr-korea.github.io/RECARE/`

## 1. 이 문서의 목적

`main` 직접 커밋에 의존하던 기존 업무를 **변경 브랜치 → Pull Request → 3개 독립 필수 검사 확인 → 병합 → 운영 도메인 재검증**으로 전환할 수 있는지 실제 문서 변경을 통해 시험한다.

이 기록은 GitHub 브랜치 보호를 무단 활성화하지 않으며, 서비스의 화면·CSS·DB·개인정보 안내·관리자 권한·RE:CARE 코드를 변경하지 않는다. PR 기능과 워크플로의 동작 검증만 다룬다.

## 2. 검증 대상 변경

- 작업 브랜치: `qa/pr-release-evidence-20261206`
- 변경 범위: 이 운영기록 문서와 README의 관리 문서 색인 링크.
- 공식 도메인·사이트맵·문의/통계/MFA 설정·RE:CARE 연결: 변경 없음.
- 외부 비용·새 저장소·새 데이터베이스·실 사용자 데이터 처리: 없음.

## 3. 당시 PR #2에서 확인한 세 가지 검사(역사적 기록)

| GitHub Actions 워크플로 | 검사 Job 이름 | 수용 기준 |
|---|---|---|
| OSR operational governance | `osr-policy-check` | 운영 정책 15개 계약시험 통과·8개 운영 파일 불변 확인 |
| OSR browser QA | `browser` | 비밀키 검사·핵심 CSS 동등성·150개 화면 조합·방문자 동선·검색·관리자 인증 모의시험 통과 |
| OSR accessibility and performance baseline | `audit` | 접근성 자동검사 58개 조합 위반 0건·Lighthouse 3개 페이지 × 3회 성능 예산 통과 |

**이 절은 PR #2 당시의 세 검사에 대한 기록이다. 2026-12-06 이후의 현행 필수 검사 후보는 9절의 네 가지다.** 브라우저/거버넌스 필수 검사는 PR 경로 필터가 없으며 접근성 품질 워크플로도 모든 PR을 검사하도록 설정되어 있다.

## 4. 검증 완료 후 병합 수용 절차

1. [ ] 변경 파일이 운영기록·README 문서로 한정되는지 확인.
2. [ ] 해당 PR의 세 검사에서 Job 상태가 모두 **success**인지 확인.
3. [ ] 어떤 검사가 skip/pending/cancelled/failure이면 병합하지 않고 근거를 확인.
4. [ ] 문서 내용에 실제 검증하지 않은 기능을 완료라고 기록하지 않았는지 검토.
5. [ ] 3개 검사 통과와 변경 범위 제한이 확인되면 PR 병합을 검토.
6. [ ] 병합 뒤 `main`의 공개 운영 정책 QA를 재확인하고, 운영 홈페이지의 화면·CMS·RE:CARE가 바뀌지 않았는지 점검.
7. [ ] 실패 시 마지막 성공 커밋으로 되돌릴 수 있도록 PR 번호·병합 SHA·실행 URL을 관리 기록에 보존.

## 5. 중요한 한계

- Pull Request 검사가 성공해도 **실제 GitHub Branch Protection이 설정되었다는 의미는 아니다**. 강제 보호 설정은 운영 권한자의 별도 승인 및 GitHub 저장소 설정이 필요하다.
- 실제 관리자 계정 MFA 강제·Supabase DB RLS 운영·이메일 발송·민감정보 처리는 이번 검증 대상이 아니다.
- Lighthouse 결과는 GitHub Actions 로컬 환경의 **실험실 성능**이다. 공개 CrUX 실사용자 데이터는 별도 API 연계 전까지 확보를 주장하지 않는다.
- 예약 실행은 GitHub Actions 자체 스케줄이며 메시지/이메일 자동 알림이 아니다.

## 6. 실패 대응

| 상태 | 우선 처리 |
|---|---|
| 거버넌스 실패 | 공개 설정 변경, CNAME·RE:CARE 링크·문의 양식·개인정보 안내 문구 수정 여부 검토 |
| 브라우저 QA 실패 | 수정 파일 영향 확인, CSS 생성/스크린샷·자원 주소·콘텐츠 검색·인증 모의테스트 실패 원인 분리 |
| 접근성·성능 QA 실패 | axe 위반 경로·요소 확인, LCP·CLS 3회 중앙값 비교, 임의로 허용 기준 상향 금지 |
| PR 체크 미실행 | 워크플로 `pull_request` 이벤트와 Check job 이름·실행 권한을 확인. 임의 병합 금지 |
| 배포 검증 실패 | 소스/실제 CDN 파일 비교, GitHub Pages 배포 상태 확인, 필요시 승인된 롤백 절차 |

관련 운영 기준: [브랜치 보호 준비서](BRANCH-PROTECTION-READY.md), [성능 회귀 기준](PERFORMANCE-GATES.md), [정기 운영점검](OPERATIONS-MONITORING.md).

## 7. 실제 PR 양성·음성 시험 결과 (2026-12-06 KST)

| 시나리오 | PR | 실제 결과 | 운영 처리 |
|---|---|---|---|
| 허용된 변경: README 및 운영문서만 수정 | [#2](https://github.com/OSR-KOREA/osr-korea.github.io/pull/2) | 정책 `osr-policy-check`, 브라우저 `browser`, 접근성·성능 `audit` 모두 success | 검증 후 Squash Merge, [db624da](https://github.com/OSR-KOREA/osr-korea.github.io/commit/db624da69e2197997eacdf824a163fad75144a0f) |
| 비승인 변경: 별도 브랜치에서 `analyticsEnabled:false` → `true` | [#4](https://github.com/OSR-KOREA/osr-korea.github.io/pull/4) | [정책 검사](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47545218981) 및 [브라우저 정책 검사](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47545218984)에서 의도한 failure 발생 | **병합하지 않고 종료**, 시험 브랜치 설정을 `main`과 동일한 blob SHA로 복원 |

음성 시험의 **failure는 검사 성공의 증거**이며 서비스 장애를 뜻하지 않는다. `main`과 실제 홈페이지·RE:CARE는 시험 과정에서 변경되지 않았다.

**확인되지 않은 사항:** 비승인 코드에 대한 GitHub의 *강제 병합 차단*은 브랜치 보호/Ruleset을 활성화하지 않았으므로 아직 검증되지 않았다. 검사 실패를 정확하게 표시하는 코드와 GitHub 설정에 의한 병합 강제 차단은 서로 다른 통제이다.

## 8. 오류 표시 우선순위 개선

비승인 설정을 시험하는 과정에서 계약시험이 원본 설정값을 전제하여 먼저 실패하면, 실제 위반 설정의 위치와 원인이 로그 뒤쪽에 묻힐 수 있음을 확인하였다. 따라서 거버넌스·브라우저·배포점검 워크플로에서 **`python tools/qa-operation-policy.py`를 계약시험보다 먼저 실행**해, 수정 불가·승인 필요 항목을 즉시 `FLAG`로 알리도록 정렬한다. 정상 설정에서는 이후 계약시험을 수행하며, 부적절한 설정에서는 가장 먼저 검증을 중단한다.

운영 정책 설정 변경이 정식 승인되기 전에는 이 검사 기준을 완화하지 않는다.

## 9. 현행 PR 필수 검사 4종 및 비승인 변경 탐지 검증 (2026-12-06 KST)

| GitHub Actions | Job | 수용 기준 |
|---|---|---|
| OSR workflow integrity | `integrity` | 워크플로 5개 자체 설정 점검 및 23개 계약시험 통과 |
| OSR operational governance | `osr-policy-check` | 공개 설정 불변 및 무결성 검사 이중 검증 |
| OSR browser QA | `browser` | 150개 화면 조합·비밀값 검사·인증 모의·검색/방문자 동선 검증 |
| OSR accessibility and performance baseline | `audit` | axe 58조합 및 Lighthouse 대표 3경로×3회 성능 예산 통과 |

- [PR #6](https://github.com/OSR-KOREA/osr-korea.github.io/pull/6) 실제 4개 검사 성공 후 병합.
- [PR #7](https://github.com/OSR-KOREA/osr-korea.github.io/pull/7): `browser`의 PR 트리거에 부적절한 경로 필터를 추가하자 `integrity`와 `osr-policy-check`가 즉시 위반을 탐지하고 의도한 Failure 기록. 미병합 종료와 시험 브랜치 원본 SHA 복원 확인.
- 변경 파일이 문서에 국한되더라도 **4개 검사가 모두 성공한 것을 확인한 뒤 병합**하는 방식을 유지한다.
- 강제 병합 차단에는 관리자 Branch Protection 설정이 추가로 필요하다. [이슈 #3](https://github.com/OSR-KOREA/osr-korea.github.io/issues/3)을 참고한다.
