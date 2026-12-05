# OSR MFA 단계적 적용 기준

## 공식 기술 기준
- https://supabase.com/docs/guides/auth/auth-mfa
- https://supabase.com/docs/guides/auth/auth-mfa/totp
- AAL1: 기존 인증, AAL2: 추가 인증 완료. 브라우저 UI만으로 접근 제어를 완료했다고 판단하지 않는다.

## 단계 및 승인 조건
1. 기존 인증 유지. 공식 SDK의 버전 고정 및 lockfile, 메모리 세션 유지, 자동 갱신 및 영구 저장 비활성 검토.
2. 선택적 TOTP 등록, QR 및 수동 등록키 표시, challenge/verify, 취소 및 세션 만료 시 비밀값 제거. 등록키를 로그·분석·저장소에 기록하지 않는다.
3. 등록된 verified factor에 대한 로그인 challenge, 잘못된 OTP 및 만료·네트워크 실패 격리시험. 등록되지 않은 기존 관리자 로그인 유지.
4. 실제 관리자 본인이 인증기 등록 및 재로그인 검증. 두 번째 인증수단 또는 승인된 복구 절차 확보. 인증수단 제거는 AAL2 및 재확인 후 수행.
5. 별도 승인 후 서버 RLS restrictive 정책으로 AAL2 적용. 기존 역할 정책 유지, anon 공개 콘텐츠 유지, 관리자 데이터 및 Storage 권한별 시험. 적용 전 복구 절차와 정책 롤백 검증.
6. 실제 운영 검증 및 보안 승인 기록 갱신.

## 금지 사항
- 단일 관리자 계정의 검증된 인증수단과 복구 절차 확보 전 MFA 강제 적용 금지.
- 운영 비밀번호·OTP·등록키를 시험 또는 저장소에 기록 금지.
- 브라우저 JWT 디코딩만으로 서버 권한 검증을 대체하지 않는다.
- 실제 운영 계정 또는 Auth 설정을 자동시험에서 변경하지 않는다.

## 현재 상태
공식 MFA 가이드 및 SDK 호출 규격 확인. changelog.md 접근 실패로 최신 전체 변경 이력 검증은 미완료.

- 격리 MFA 모듈: tools/mfa-flow.mjs, tools/mfa-panel.mjs (운영 관리자 화면에서 미사용).
- MFA 인증 모듈 단위시험 11/11 및 Chromium 320px·390px·1440px 브라우저 회귀시험: Actions 47452226375 통과.
- 추가 구현: 안전한 SVG QR 이미지 표시(허용 요소/속성 검사), 수동 등록키, 취소 시 신규 미검증 factor만 unenroll 요청, 등록 지연 응답의 정리, 정리 실패 보고. 2026-12-05 기준 신규 QR·서버정리 회귀시험 통과. axe-core 4.10.3을 적용한 WCAG 2.1 A/AA 320·390·1440px 추가시험 Actions 47452379823 통과 (자동 탐지 위반 0).
- 인증 확인 시도가 있었고 결과가 불확실한 경우에는 이미 인증된 factor를 잘못 삭제하지 않도록 자동 정리를 보류한다. 별도 수동 확인 필요.
- 운영 계정/토큰/서버 Auth 설정/RLS 미변경. 실제 관리자 인증수단 등록 및 복구 미실시.

## 시범 모듈 제한 및 검수
- mock SDK와 격리 Chromium 기반 검증이며 실제 Supabase 인증 서비스의 성공을 입증하지 않는다.
- 원본 QR SVG를 HTML로 삽입하지 않고, 제한된 SVG만 브라우저 내 이미지 data URI로 렌더링한다. 거부된 QR은 수동 등록키를 사용한다.
- 화면 취소에 따른 서버 해제는 실패 가능하므로 별도 onCleanupError 결과 처리 및 미검증 factor 상태 확인 필요.
- OTP 검증 요청이 시작되면 취소 버튼을 비활성화하여 모호한 중복 상태를 줄인다.
- SDK 버전 고정, lockfile, 실제 복구수단, 실패 로그에서 비밀정보 누출 점검, 서버 AAL2 권한정책 및 롤백 준비를 마친 뒤 운영 적용한다.


## AAL 로그인 사전검증 및 세션 종료 안전장치 (2026-12-05)
- `tools/mfa-gate.mjs`: 공식 AAL `currentLevel/nextLevel` 조합에 따라 legacy / enroll / challenge / ready / blocked를 분리한다.
- `aal1 → aal2`는 verified TOTP factor를 확인해야만 challenge로 진행한다. factor 조회 실패, 불일치, 지원하지 않는 상태는 기존 로그인으로 우회하지 않는다.
- 사전검증이 진행되는 동안 로그아웃·세션 만료로 AbortSignal이 중단되면 이전 응답으로 인증 화면 또는 관리자 접근 콜백을 재실행하지 않는다.
- `tools/mfa-panel.mjs` 외부 dispose(로그아웃·세션 만료)는 이번 등록에서 생성된 미검증 factor의 해제를 시도한다. challenge 모드의 기존 verified factor는 삭제하지 않는다.
- Actions 47452823886: MFA 단위시험 총 23/23 및 320/390/1440px 사전검증 브라우저 시험 통과.
- Actions 47452927147: 외부 세션 종료 시 신규 factor 정리·기존 factor 보존 Chromium 3개 뷰포트 통과.
- AbortSignal을 이용한 지연 응답 검증 포함 Actions 47453024022 통과: MFA 단위시험 26/26, 320·390·1440px 브라우저 시험 완료. 관리 포털 통합검사도 같은 시점 별도 성공.

## 운영 인증 연동 전 필수 아키텍처 검토
- 현재 `cms/api.js`는 Supabase GoTrue REST 로그인 결과의 access token만 메모리에 유지한다. MFA 검증 이후 서버가 발급한 새 AAL2 토큰을 기존 게시물·문의·통계 REST 요청이 사용하도록 통일해야 한다.
- 공식 Supabase SDK를 별도로 초기화하더라도 SDK 세션과 기존 CMS 토큰이 독립적으로 남아 있으면 프런트엔드 AAL2 표시와 서버 RLS 권한이 일치하지 않을 수 있다. **인증 세션의 단일 소유자 또는 검증된 토큰 이관 규약이 확립되기 전 운영 연계 금지**.
- 이 단계의 `onReady` 콜백은 UI 전용이며 서버 RLS 승인 및 실제 인증 검증을 대체하지 않는다.
- 공식 SDK 의존성 버전·lockfile 및 자동 갱신·영구 저장 설정, 실제 로그인 후 토큰 교체·만료·로그아웃 회귀시험을 완료할 것.

## 운영 CMS 단일 토큰 MFA 사전연동 (2026-12-05)
- 공식 소스 확인: Supabase Auth `supabase/auth` OpenAPI `/factors` 및 `supabase/auth-js`의 `_enroll`, `_challenge`, `_verify`, `_listFactors`, `_getAuthenticatorAssuranceLevel` 구현.
- `cms/api.js`는 서버 `GET /auth/v1/user`로 AAL2 후보 토큰의 사용자 신원을 검증하고 JWT `aal=aal2` 및 `sub`/만료를 확인한 다음 기존 CMS access token 하나만 교체한다. 재검증 도중 logout/재로그인이 발생하면 변경을 차단한다.
- 과거 access token으로 시작한 요청의 늦은 HTTP 401 또는 성공 응답은 새 세션을 종료하거나 오래된 데이터를 화면에 전달하지 못하도록 무효화한다.
- 권장 경로 `tools/mfa-rest-flow.mjs`: 기존 CMS 인증 토큰으로 GoTrue REST MFA 요청(등록, 목록, challenge, verify, 미검증 해제)을 실행한다. 새 SDK 및 영속 인증저장소를 생성하지 않는다.
- 대체 경로 `tools/mfa-cms-bridge.mjs`: 격리 SDK 계약 검증용. 운영에서는 직접 REST 경로를 우선 검토한다. SDK 경로 채택 시 별도 버전 고정/lockfile 및 세션 중복 검증 필요.
- `cms/mfa-optin.mjs` 및 `cms/admin.js`: MFA 옵션이 활성화된 경우에만 기존 로그인 **후·관리자 역할 조회 전** 인증 절차를 수행한다. 세션 종료/취소/5분 제한으로 화면을 정리한다.
- `cms/config.js` 기본값: `mfaEnabled:false`, `mfaEnrollmentRequired:false`. 실제 관리자 로그인/DB/Auth/RLS/계정 MFA 수단은 변경하지 않았다.
- Actions 47454019822: 기존 MFA + CMS 단일 토큰 + GoTrue REST 계약 단위시험 **50/50 통과**. Actions 47454107877: 320/390/1440px Chromium에서 GoTrue REST MFA challenge 및 AAL2 CMS 인증전환 통과.
- opt-in CMS 관리자 페이지 로그인 4개 시나리오(미등록, 등록됨, 불일치 차단, 등록 취소)는 **Actions 47454907976**에서 모두 통과했다. 기존 관리자 13개와 합쳐 17/17 통과했다.
- 출시 차단조건은 그대로 유지: 단일 관리자 실계정 등록·복구, 실서버 인증 및 재로그인, 유출 비밀번호 차단, 민감정보 노출·로그 점검, RLS AAL2 정책 별도 승인 및 롤백 검증.

## 직접 REST 방식 구현 시 주의
- `/auth/v1/user`의 `factors`가 배열이 아니거나 API 응답이 불명확하면 MFA 판정을 실패로 처리한다.
- 새로운 미검증 factor의 등록 응답이 로그아웃·네트워크 실패로 소실되면 클라이언트가 서버 해제를 재시도할 식별자를 확보하지 못할 수 있다. 실제 운영 전 미검증 factor 정리·복구 절차를 별도로 마련한다.
- 클라이언트의 AAL 판정만으로 접근제어가 완료되지 않는다. 서버 Auth가 토큰을 검증하고 RLS가 최종 접근을 제한해야 한다.

## 회차 최종 자동시험 증적
- Actions 47454907976 (커밋 f334978): MFA Node.js 단위시험 51/51, Playwright 320·390·1440px MFA 브라우저 시험 통과, 관리자 인증 회귀 17/17 통과. 테스트 자격정보 및 OTP는 모두 가상값.
- 기존 OSR 일반 관리자 기능은 MFA 스위치 비활성값으로 기존 방식 유지. `cms/config.js`에는 `mfaEnabled:false`, `mfaEnrollmentRequired:false`가 유지된다.
- 관리자 사전검증은 MFA 플래그 활성화 시 `cms/mfa-optin.mjs`를 동적 불러오기하여 실행하며 `osr_admins` 역할 조회 전에 추가 인증을 끝낸다.
- 등록 중 사용자가 직접 취소한 경우에는 이번 등록의 미검증 factor 서버 정리 요청이 완료된 후 로그인 화면으로 되돌아간다. 세션 만료/통신 두절 시 서버 정리를 보장할 수 없으므로 별도 운영 복구 절차 필요.
- 미완료: 실제 계정 등록, 2번째 MFA/복구, 비밀번호 유출 보호 활성화, AAL2 RLS 및 백엔드 권한 시험, 실제 운영 승인은 일절 실행하지 않음.


## 2026-12-05 보안·복구 후속 리빌드 검증
- 여러 개의 verified TOTP factor가 있을 때 첫 번째만 자동 선택하던 제약을 수정. 중복/미검증 factor를 제외하고 최대 10개에서 기기를 선택하며 인증 도중 다른 등록 앱으로 전환할 수 있다.
- `cms/mfa-backup.mjs`를 최고관리자 AAL1 최초 등록과 최고관리자 AAL2 예비 등록에 재사용. 일반 editor에는 등록 관리 버튼이 표시되지 않도록 분리했다.
- 운영 설정은 여전히 `mfaEnabled:false`, `mfaEnrollmentRequired:false`. 테스트 환경에서만 기능을 활성화해 검증.
- Actions **47456692795 성공**: MFA 단위시험 55/55, 관리자 인증 시나리오 21/21 및 320px·390px·1440px Chromium 최초·예비 등록/복구 경로 통과. 기존 인증 앱 보존 및 안전한 취소를 가상 인증 응답으로 검증.
- `docs/MFA-RECOVERY-DRILL.md`에 실제 기기 2대 등록, 별도 브라우저 재로그인, 책임자 승인, 보안 사전점검 및 장애 시 중단 기준을 명시.
- Actions **47456884817 성공**: PostgreSQL 17 임시 데이터베이스에서 MFA restrictive RLS 정책 모의시험. anon 공개 게시물 유지, AAL1 관리자 조회/쓰기 차단, AAL2 관리자 수정 가능, 기존 permissive 정책 보존, 최종 ROLLBACK. 운영 DB에는 변경 없음.
- 실제 계정 verified factor 0, 단일 관리자 계정 및 유출 비밀번호 보호 미활성화 경고 1건이 남아 있어 MFA/RLS 운영 강제는 계속 보류한다.


## 2026-12-05 로그인/로그아웃 동시성 안정화 (후속)
- `cms/api.js`에서 로그아웃 요청 즉시 메모리 토큰·만료시각·사용자 ID를 무효화한다. 서버 취소 요청은 종전 토큰으로 별도 전송한다. 서버가 늦게 응답하거나 오류를 반환해도 신규 로그인 토큰을 삭제하지 않는다.
- 동일한 브라우저에서 비밀번호 로그인 요청이 중복되면 가장 최근 요청만 자격정보를 채택하도록 `loginAttempt`를 검사한다.
- 토큰 교체 시 이전 버전으로 요청한 HTTP 응답뿐 아니라 **응답 본문 읽기가 지연된 결과**도 폐기한다.
- `cms/admin.js`는 서버 로그아웃 완료를 기다리지 않고 관리자 화면·비밀번호 입력값을 즉시 지운다. 서버 로그아웃 실패 시 로컬 삭제는 유지하고 별도 경고만 표시한다.
- `tools/qa-mfa-session.mjs`에 로그아웃 서버 지연·실패, 새 로그인과 겹친 로그아웃, 중복 로그인 경합, 이전 토큰 응답 본문 지연 등 5개 시험을 추가했다.
- Actions **47460381535 성공**: 신규 시험 포함 MFA 단위시험 **60/60** 통과. 최신 전체 브라우저 회귀시험은 별도 작업 실행 결과를 확인해야 한다.
- Auth/DB/RLS 운영 설정은 변경하지 않았으며 `mfaEnabled:false`, `mfaEnrollmentRequired:false`를 계속 유지한다.

## 2026-12-05 운영 전 보안 검증 게이트 갱신

- 인증 세션 경합: Actions **47460538792**, MFA 단위시험 60/60·관리자 인증 회귀 22개 성공. 로그아웃 즉시 로컬 화면/토큰 무효화, 서버 취소 응답 지연, 중복 로그인, AAL2 전환 중 이전 응답 폐기 검증.
- 게시물·Storage 제한정책: Actions **47460834398**, PostgreSQL 17 임시 DB 격리 검증 성공. 공개 이미지/다른 버킷 읽기 유지, AAL1 초안 이미지·업로드 차단, AAL2 허용정책 내 접근 유지. 운영 정책 변경은 없음.
- 실제 `public` OSR 테이블 9개 및 `storage.objects` 미디어 관련 정책 3개 적용 영향분석은 [MFA-RLS-IMPACT.md](MFA-RLS-IMPACT.md)에 분리 기록했다.
- **운영 적용 보류 조건 유지:** 최고관리자 실제 인증 앱 2대 등록·재로그인, 유출 비밀번호 보호 설정 보완, 문의 관리 별도 인증 연계, 서버 RLS 정책의 권한·공개 콘텐츠 보존 및 롤백 승인 필요.


## 2026-12-05 MFA 등록 취소 경합 최종 보완 및 문의관리 권한

- 명시적 등록 취소 과정에서 `tools/mfa-panel.mjs`는 대기 중인 `POST /auth/v1/factors` 응답과 해당 factor의 `DELETE` 결과를 확인한 후 세션 종료를 통지한다. 등록 중 취소 화면은 '등록 취소 중' 상태를 표시한다.
- Actions **47461519525 성공**: MFA 단위시험 60/60, 등록·삭제 응답을 각각 지연시킨 Chromium 및 실제 CMS 로그인 화면 회귀시험 포함 관리자 인증 23/23 통과.
- 네트워크 강제 단절/서버 응답 불명확/세션 만료의 경우 삭제 성공이 보장되지 않는다. 미검증 수단은 운영자가 `docs/MFA-RECOVERY-DRILL.md` 절차에 따라 확인한다.
- `cms/contact-admin.js`는 별도 Supabase Auth 세션이 아닌 기존 CMS 세션을 공유한다. 문의 관련 데이터는 기존 `osr_private.can_contact()` 권한과 AAL2의 교집합을 검증해야 한다.
- Actions **47461662999 성공**: PostgreSQL 17 격리 DB에서 문의 관리 익명/담당자 AAL1·AAL2/비담당 editor/owner 다섯 흐름의 RLS 정책 모의시험 통과. 기존 허용정책 보존·ROLLBACK 확인. **운영 RLS 변경 아님**.
- 보안 함수 권한 검토: `role_for_current_user()`의 anon EXECUTE 권한 존재를 확인, 최소권한 재검토 필요. 해당 함수는 JWT 사용자 본인 역할을 조회하며 이 사실만으로 정보 유출은 확정할 수 없다.
- 운영 기능 스위치 `mfaEnabled:false`, `mfaEnrollmentRequired:false` 유지. 관리자 계정 1, 인증 앱 verified 0, unverified 0 상태. 사용자 승인 없는 실제 factor 등록과 서버 강제 정책은 계속 금지한다.


## 2026-12-05 최고관리자 MFA 등록 권한 이중 확인

- 초기·예비 인증 앱 등록 UI는 `cms/admin.js`의 메뉴 표시 검사뿐 아니라 `cms/mfa-backup.mjs` 내부에서 실제 `osr_admins` RLS로 조회 가능한 `owner` 역할을 재확인한다.
- 직접 URL/모듈 호출에도 `owner` 결과가 없으면 등록 화면을 제공하지 않는다. 화면을 연 뒤 역할이 회수된 경우에도 **등록 요청 직전 다시 검사**하며 실패 시 `/auth/v1/factors` POST를 호출하지 않는다.
- `osr_admin_read` 현행 정책의 READ-ONLY 확인: 사용자 자신의 행 또는 `role_for_current_user()='owner'`인 경우에만 관리자 정보를 읽는다. 이 권한 검사는 기존 RLS 결과를 사용하지만, Auth 본래의 사용자 계정 MFA 등록 API 자체에 OSR owner 제한을 걸어주는 것은 아니다.
- 최고관리자 권한 상실 시 UI 차단과 운영 데이터 권한은 별개로 검증한다. 실제 서버 데이터 접근은 기존 역할별 RLS가 최종 판정한다.
- Playwright 시험: 일반 편집자가 모듈을 직접 불러 초기/예비 등록을 시도하는 경우, 등록 화면을 연 뒤 권한이 회수되는 경우를 각각 거부하는 신규 회귀 시나리오 추가. **Actions 47462937572에서 320/390/1440px 직접 호출 차단 및 권한 회수 후 등록 차단 통과**.
- 실제 운영 MFA 스위치, 기존 운영 계정, Supabase Auth, 데이터베이스 RLS는 변경하지 않았다.

- 2026-12-05 Actions **47462937572** 실제 검증 성공: Node MFA 60/60, 관리자 인증 회귀 23/23, RLS owner 사전검증 및 등록 직전 재확인, 직접 호출·권한 회수 시 초기/예비 등록 차단, Chromium 320·390·1440px 통과. 이 결과는 가상 Auth/DB 응답 기반이며 운영 계정 등록 또는 실서비스 MFA 활성화 증적은 아니다.
