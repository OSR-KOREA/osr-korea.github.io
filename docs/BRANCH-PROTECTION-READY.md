# OSR 공식 홈페이지 main 브랜치 보호·필수 검사 적용 준비서

작성: 2026-12-06(KST)  
대상: `OSR-KOREA/osr-korea.github.io` / `main`  
적용 상태: **검증 코드와 Pull Request 실행 조건 준비 완료, GitHub 브랜치 보호 규칙 자체는 미설정·미검증.**  
이 문서는 홈페이지 콘텐츠·관리자 권한·공개 인증 설정을 변경하지 않는다.

## 1. 목적과 비용

- 홈페이지 변경은 가능한 새 작업 브랜치 → Pull Request → 검증 → 승인 → `main` 병합 → 실제 도메인 배포 확인 순으로 관리한다.
- GitHub의 공개 저장소 브랜치 보호 기능은 GitHub Free 및 GitHub Free for organizations에서도 이용 가능하다고 공식 문서에 안내돼 있다. 조직 및 저장소의 실제 권한/활성화 여부는 관리자가 확인한다.
- 기존 Github Actions에서 사용하는 무상 검증을 재사용하므로, 새 외부 유료 서비스를 도입하지 않는다. 단, 실행 빈도와 GitHub 사용 한도는 별도 확인한다.
- 설정을 활성화하면 지금까지의 **직접 `main` 커밋 방식**이 제한될 수 있으므로, 운영 권한자가 적용 시점과 승인 인력을 결정한다.

## 2. 현재 필수 검사 후보

| 필수 검사 후보(실제 GitHub Checks 표시를 확인해 선택) | 역할 | PR 트리거 |
|---|---|---|
| `OSR workflow integrity / integrity` | 필수 검증 워크플로 5개 자체의 PR 트리거·권한·검사 축소·실패 우회 점검 | 모든 PR |
| `OSR operational governance / osr-policy-check` | 공개 문의·통계·MFA/개인정보·공식 도메인·RE:CARE 운영 설정 검사 | 모든 PR |
| `OSR browser QA / browser` | 공개 비밀키·CSS·버전·모바일/PC 150개 화면·검색·관리자 인증 모의 회귀 | 모든 PR |
| `OSR accessibility and performance baseline / audit` | 접근성 WCAG axe + Lighthouse 3×3 실험실 성능 예산 | 모든 PR |

- 필수 검사 이름은 GitHub의 PR 화면에서 최신 완료된 **실제 체크 컨텍스트**를 확인하고 지정한다. 위 이름은 워크플로·job 식별자 기준의 예상 표기다.
- 동일한 job 식별자 중복으로 인한 불명확성을 방지하려고 운영 정책 작업은 `osr-policy-check` 고유 이름으로 변경했다.
- `OSR live public deployment smoke / verify`는 현재 **배포 후 main에서만 실행**하는 작업이므로 PR 필수 검사로 요구하지 않는다.
- `OSR browser QA`의 `pull_request` 이벤트는 모든 PR에서 실행되도록 경로 필터를 없앴다. `main` push는 기존 경로 필터를 유지한다. GitHub의 필수 검사에서 **경로 조건으로 skipped인 검사가 영구 pending**이 되는 문제를 예방하기 위한 조치다.
- `merge_group`은 현재 사용 설정하지 않는다. 향후 merge queue를 활성화한다면 관련 필수 검사 워크플로에 `merge_group` 이벤트를 추가해야 한다.
- 브랜치 보호 전환 이후에는 필수 검사 대상 PR 커밋 메시지에 `[skip ci]` 같은 CI 생략 지시를 사용하지 않는다. 필수 검사가 보류 상태로 남아 병합을 막을 수 있다.

## 3. 관리자 승인 후 적용 절차(수동)

1. GitHub 저장소 → **Settings → Branches → Add branch protection rule** 또는 **Settings → Rules → Rulesets**에서 사용 가능한 보호 설정 화면을 열고 대상 `main`을 지정한다.
2. **Require a pull request before merging**를 검토한다. 승인 리뷰 수는 실제 승인 권한자가 별도로 있는 경우에만 현실적인 수로 지정한다. 1인 운영인데 타인 리뷰를 의무화하면 일상 업무가 막힐 수 있다.
3. **Require status checks to pass before merging**에 위 4개 체크를 등록한다. 실제 최근 PR에서 이 체크들이 모두 실행되는지 먼저 확인한다.
4. **Allow force pushes / Allow deletions**는 활성화하지 않는다. 특별한 유지보수나 비상복구가 필요한 경우 운영 관리자의 별도 절차를 마련한다.
5. 최초에는 시험용 변경 브랜치와 PR로 체크가 정상 발생하는지 확인한다. 통과 확인 없이 조직 전체 정책으로 확대하지 않는다.
6. 실제 설정 이후 `main` 직접 수정은 중지하고 브랜치/PR 흐름으로 전환한다. 실패 시 GitHub Actions 요약 및 `docs/OPERATIONS-MONITORING.md`를 참고한다.
7. 긴급 장애 시에는 운영 승인권자가 규칙·권한 상태를 확인하고 승인된 복구 절차로만 조치한다. 우회 권한을 임의로 부여하지 않는다.

## 4. 운영 설정 변경 승인 조건

현재 기준을 잠그는 `tools/qa-operation-policy.py`는 다음 항목이 변경될 경우 PR에서 실패한다.

- `analyticsEnabled:false`, `contactEnabled:false`, `mfaEnabled:false`, `mfaEnrollmentRequired:false`, `turnstileSiteKey:''`.
- 문의 페이지의 `contact-form` hidden / `contact-fields` disabled.
- 개인정보 안내가 운영 전 검토 초안이며 현재 통계가 비활성화된다는 고지.
- 공식 `CNAME`, `robots.txt`, `sitemap.xml`의 도메인, 메뉴의 RE:CARE 별도 진입 주소.
- 메인/문의 페이지 외부 스크립트 무단 추가.

운영 개시나 보안정책 강화가 정식 승인될 때에는 **기능 코드와 이 검사 기준, 테스트, 개인정보 안내, 운영 문서를 하나의 검증 가능한 PR에서 함께 수정**한다. 단순히 실패 검사를 지워서 우회하지 않는다.

## 5. 확인된 검증

- [운영 정책 자동시험](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543691585): 15/15 계약시험 통과, 현재 공개 파일 8개 정책 검사 PASS.
- [브라우저 QA 47543882845](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543882845): **성공**. 운영 정책 15개·공개 키 11개 검사, 화면 150개 조합·방문자 동선 12그룹·검색·게시물 9그룹, CSS 픽셀 비교 통과.
- [접근성·성능 QA 47543882858](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543882858): **성공**. axe 58개 조합 위반 0건, Lighthouse 예산 3/3 통과(메인 LCP 중앙값 1,804.9ms, 연구자료실 1,728.1ms, 문의 1,727.9ms; 로컬 실험실 수치).
- 위 결과는 **main의 push CI 검증**이며, 보호 규칙을 적용한 실제 PR 병합 허용/차단 시험까지 했다는 뜻은 아니다.
- [공개 도메인 정기 운영점검](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47543100627): 115개 소스 비밀값 검사·41/41 배포 일치·78/78 정적 자원·공개 기능 정상.
- 브랜치 보호의 실제 GitHub 적용·관리자 승인 상태는 이번 도구 권한 범위에서 확인하거나 변경하지 않았다.

공식 참고:
- [GitHub Managing protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches)
- [GitHub Troubleshooting required status checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)

## 6. PR 안전성 양성·음성 실증 (2026-12-06 KST)

- [정상 PR #2](https://github.com/OSR-KOREA/osr-korea.github.io/pull/2): 정책·브라우저·접근성/성능 3개 PR 체크 모두 성공. 승인 범위의 문서 2개만 변경한 뒤 Squash Merge 완료.
- [거부 시험 PR #4](https://github.com/OSR-KOREA/osr-korea.github.io/pull/4): `qa/policy-negative-20261206` 브랜치에서 방문자 통계 설정을 의도적으로 활성화. [정책](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47545218981) 및 [브라우저](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47545218984) 체크 모두 의도한 failure. **병합 없이 PR 종료**, 변경 설정은 정확히 원상복구했으며 `main` 변경 없음.
- 음성 시험이 검증한 것은 **정책 위반 탐지 및 체크 실패 신호**이다. GitHub 자체의 Merge 권한 강제 차단은 아직 적용·검증되지 않았다.
- 관리자 승인 필요 이슈: [#3 — main 브랜치 보호](https://github.com/OSR-KOREA/osr-korea.github.io/issues/3) (열린 상태 유지). 실제 보호 규칙, 승인 인원, 비상복구 절차는 관리자가 결정한다.

기본 권고: 실제 Branch Protection 사용을 결정하기 전까지도 새로운 변경은 **PR 생성 → 체크 4종 모두 성공 → 파일 변경 범위 검토 → 병합**의 절차를 지킨다.

## 7. 검증체계 무결성 검사 추가 및 시험 (2026-12-06 KST)

- [PR #6](https://github.com/OSR-KOREA/osr-korea.github.io/pull/6): `integrity` 신설, 워크플로 5개 및 변조 계약시험 **23/23 통과**; `osr-policy-check`, `browser`, `audit`도 모두 성공한 뒤 [755786d](https://github.com/OSR-KOREA/osr-korea.github.io/commit/755786dad831fcb6db0b5bf5a611462a9038cb3b)로 병합.
- [시험 PR #7](https://github.com/OSR-KOREA/osr-korea.github.io/pull/7): `osr-browser-qa.yml`에 잘못된 PR 경로 제한을 넣자 [독립 무결성 검사](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547549940)와 [운영 정책 검사](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47547550011)가 모두 **의도한 Failure**를 기록함. 미병합 종료 후 시험 브랜치는 원본과 동일한 blob SHA로 복원.
- 새 필수 검사 후보는 **`integrity`, `osr-policy-check`, `browser`, `audit` 4종**. `verify`는 병합 후 배포 상태 검사용이므로 PR 필수 체크 후보에서 제외.
- **강제 병합 차단 미적용**: GitHub 관리자가 Branch Protection을 활성화하기 전에는 검증 실패 신호와 GitHub 병합 권한 통제를 혼동하지 않는다. 결정 기록은 [이슈 #3](https://github.com/OSR-KOREA/osr-korea.github.io/issues/3)에 유지.
