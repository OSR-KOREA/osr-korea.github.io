# OSR V1.8.0 운영 보안 승인 체크리스트

2026-12-05 KST 읽기 전용 재진단: 보안 WARN 1 (auth_leaked_password_protection), 관리자 1, 검증된 MFA 수단 0, 문의 0, RLS 적용 public 테이블 9.

## P0 인증
- [ ] Supabase Dashboard Auth 설정에서 유출 비밀번호 차단 지원 여부 및 요금제 확인 후 활성화. [공식 안내](https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection)
- [ ] 관리자 MFA 등록 및 실제 인증 흐름 구현·검증. 기존 세션과 복구 경로 확보 후 별도 브라우저에서 로그인 시험.
- [ ] 검증된 인증수단과 복구 절차 확보 후 서버 권한 정책에서 MFA 강제 여부 승인. 프론트엔드 표시만으로 강제하지 않는다.
- [ ] 보안 Advisor 재검사 및 결과 기록.

## P0 개인정보
- [ ] 보유기간 및 법정 보존 예외 승인. 현재 안내문은 제안이며 파기 함수는 종료 후 90일 초과 조건이다. 문구와 실행 주기를 일치시킨다.
- [ ] 가상자료를 사용한 격리 환경 파기 및 연관 기록 삭제 검증.
- [ ] 스케줄, 실패 알림, 파기 로그, 백업 보유기간 승인 후 자동 파기 활성화.

## P1 문의 및 RECARE
- [ ] 승인된 테스트 수신처로 실제 문의 접수 및 이메일 전달 확인. 가상자료만 사용.
- [ ] RECARE 실제 운영 전 서버 인증, 권한 분리, 데이터 격리, 감사로그, 개인정보 처리 및 복구 검증.

현재 상태: 운영 보안 승인 대기. Auth 설정 변경 도구가 제공되지 않아 이번 재진단에서는 설정 및 데이터 변경을 수행하지 않았다.

## 2026-12-05 격리시험 증적
- 관리자 회귀시험 Actions 47448954172: 13/13, 페이지 150, 검색 6 성공. 통계 CSV 및 문의 권한은 mock/격리 설정 검증이며 운영 기능 플래그는 false 유지.
- PostgreSQL 17 파기 시험 Actions 47449450026: 성공. 가상 7건 중 2건 파기, 5건 보존, 연관 삭제, 파기 로그, 재실행 및 ROLLBACK 확인. 운영 함수 직접 실행은 아님.
- 잔여 승인 조건: 보유기간 문구와 실제 90일 초과 조건 및 스케줄 일치, 백업 보존·파기 정책, 운영 함수 검증, MFA 등록 및 복구, 실제 문의 전달. 자동 파기 활성화 금지(승인 전).

## 2026-12-05 MFA 격리 코드 검증 및 운영 비적용 확인
- MFA 흐름/화면 소스는 `tools/mfa-flow.mjs`, `tools/mfa-panel.mjs`에만 있으며 운영 관리자 페이지에 연결하지 않았다.
- 자동시험 Actions 47452226375: SDK 응답 mock 기반 단위시험 11/11, Chromium 320px·390px·1440px 통과. 긴 수동 등록키 가로 넘침 없음. axe-core WCAG 2.1 A/AA 3개 뷰포트 자동검사 Actions 47452379823 성공, 탐지 위반 0. 수동 접근성 검증 별도 필요.
- 등록 취소 시 이번 등록으로 생성된 미검증 인증수단에만 해제를 요청한다. 확인 요청이 이미 발생해 상태가 불확실하면 자동 삭제를 보류하고 수동 확인한다.
- 2026-12-05 OSR Supabase 읽기 전용 검사: 관리자 1, verified MFA 0, unverified MFA 0. 운영 인증 변경 없음.
- 보안 Advisor 경고 `auth_leaked_password_protection` 1건 유지. 지원 요금제/계정 정책 확인 후 활성화 검토.
- 출시 전 필수: 인증 SDK 버전·lockfile, 인증 토큰 메모리 관리와 만료 대응, 실제 등록·재로그인·복구 확인, 정리 실패 메시지 운영 표시, AAL2 서버 RLS 승인 및 롤백 검증.


## 2026-12-05 MFA 로그인 분기 및 세션 중단 검증
- Actions 47453024022: MFA 단위시험 26/26, Playwright Chromium 320/390/1440px 통과. 등록된 TOTP의 OTP challenge, 미확인 factor의 우회 차단, AbortSignal에 의한 비동기 결과 폐기, 세션 외부 종료 후 신규 미검증 factor 정리·기존 verified factor 보존을 포함한다.
- 운영 관리자 로그인은 계속 기존 `cms/api.js` GoTrue REST 메모리 토큰을 사용한다. 격리 MFA SDK 모듈과 운영 세션을 연결하지 않았으므로 실사용 MFA로 판정 금지.
- **출시 차단조건:** AAL2 확인 후 REST 요청에 실제 AAL2 access token이 적용되는 단일 인증세션 구조를 구현·시험해야 한다. 두 개의 별도 클라이언트 토큰 상태로 MFA 적용 금지.
- 공식 SDK 버전/lockfile, 오프라인 OTP/복구, 관리자 실계정 재로그인, 관리자 권한 및 RLS 회귀검증을 마치기 전 AAL2 restrictive RLS 정책 실행 금지.
- 2026-12-05 읽기 전용 보안 진단: verified MFA 0, unverified MFA 0, `auth_leaked_password_protection` WARN 1 유지. 임의의 운영 설정 변경 없음.


## 2026-12-05 CMS MFA 단일 토큰 파일럿 연동
- `cms/api.js` AAL2 후보 토큰 `GET /auth/v1/user` 서버 확인 → 동일 사용자·만료·AAL2 확인 → CMS 메모리 토큰 교체. 이전 토큰으로 보낸 요청이 늦게 돌아와도 새 토큰을 지우지 못하도록 세션 버전을 검사한다.
- `tools/mfa-rest-flow.mjs`: 기존 CMS 인증 헤더로 Supabase GoTrue 등록/목록/challenge/verify/삭제 요청. 별도 SDK 인증 세션 또는 로컬스토리지는 사용하지 않는다.
- `cms/mfa-optin.mjs`와 `cms/admin.js`: **MFA 로그인 검증이 끝나기 전에는 osr_admins 역할 조회를 실행하지 않도록 연결**. 동작시간 상한 5분, 취소 및 기존 세션 종료 처리.
- `cms/config.js` 기본값 `mfaEnabled:false`, `mfaEnrollmentRequired:false`. 운영 토큰·관리자 계정·Auth 설정·RLS 정책에 대한 실제 변경 없음.
- Actions 47454019822: 격리 MFA/세션/GoTrue REST 단위시험 50/50 성공. Actions 47454107877: Chromium 320/390/1440px GoTrue REST 단일 세션 연계 성공.
- 관리자 화면에서 기능 스위치만 시험상 켠 4가지 MFA 시나리오 및 기존 13개 인증 테스트는 Actions 47454907976에서 17/17 성공. 동일 실행의 MFA 단위시험 51/51, PC·모바일 브라우저 검사 성공. 운영 설정은 비활성 유지.
- **MFA 실서비스 사용 및 강제 적용은 승인 전 금지.** 현재 검증된 관리자 MFA 수단 0건, 유출 비밀번호 보호 WARN 유지. 실제 사용자 본인의 인증 앱 등록·백업 수단·분실 복구 및 AAL2 제한 RLS 검증이 별도 필요.


## 2026-12-05 MFA 최초 등록·예비수단·RLS 격리시험 최종 확인
- `cms/config.js`는 `mfaEnabled:false`, `mfaEnrollmentRequired:false` 유지. 실계정 MFA 등록과 운영 RLS 강제 정책은 모두 미실시.
- Actions **47456692795**: MFA 단위시험 **55/55** 통과. 관리자 인증 13개 기존 + MFA 추가 8개 = **21/21** 통과. Chromium 320/390/1440px에서 최초 인증 앱 등록, 별도 예비 인증 앱 등록, 두 인증 앱 선택, 취소·세션 종료 및 editor 메뉴 차단 확인.
- Actions **47457002601**: PostgreSQL 17 격리 RLS 시험 통과. 익명·AAL1 공개 읽기 유지, AAL1 관리자 읽기 및 게시물 INSERT/UPDATE/DELETE 차단, AAL2 관리자 읽기·게시물 CRUD 허용, 기존 permissive 정책 5개 보존 및 전체 ROLLBACK.
- 실제 정책 적용 전에는 `osr_posts` 공개 조회(익명/인증회원)와 관리자 초안 접근을 구분하는 별도 SELECT restrictive 정책을 설계하고, 나머지 8개 OSR 테이블의 권한별 영향과 Storage 권한을 추가 검증해야 한다. 임시 fixture 결과를 운영 승인으로 대체하지 않는다.
- 읽기 전용 운영 점검: 관리자 계정 1, verified MFA 0, unverified MFA 0, 문의 0, 파기 이력 0. Supabase Advisor `auth_leaked_password_protection` 경고 1건 유지.
- 실계정 운영 전 `docs/MFA-RECOVERY-DRILL.md` 승인 절차와 실제 별도 기기 2대 독립 로그인 성공, 유출 비밀번호 차단, RLS·복구 승인 필요.


## 2026-12-05 인증 세션 경합 및 Storage 권한 후속 검증

- `cms/api.js`: 로그아웃 즉시 로컬 토큰 삭제, 서버 로그아웃 지연/실패와 새 로그인 간 경합 차단, 중복 로그인 응답 순서 검증, AAL2 토큰 교체 이후 오래된 HTTP 응답 본문 폐기.
- `cms/admin.js`: 서버 로그아웃 응답 전 관리자 화면·비밀번호 입력값 선제 제거.
- Actions **47460538792** 성공: MFA 단위시험 **60/60**, 관리자 브라우저 회귀 **22개(기존 13 + MFA 8 + 로그아웃 지연 1)** 및 MFA 3개 화면 크기 시험 통과.
- Actions **47460834398** 성공: 게시물·관리자 RLS 격리시험과 별도 Storage 정책 격리시험 전수 통과. AAL1 비공개 이미지/업로드 차단, 공개 이미지·타 버킷 기존 접근 유지, AAL2 업로드/조회 허용, 최종 ROLLBACK 확인.
- `docs/MFA-RLS-IMPACT.md`: 실제 OSR 9개 테이블과 Storage 정책 3개 읽기 전용 영향분석. 문의 관리의 별도 로그인 기능에는 AAL2를 성급하게 강제하지 않는다.
- GitHub MFA 자동검사 경로 필터는 `cms/mfa-backup.mjs`까지 확대하고 push/pull_request 범위를 통일했다.
- 운영 DB/Storage/Auth 설정·계정·RLS 변경 없음. 최고관리자 1명, verified factor 0, unverified factor 0, 유출 비밀번호 보호 WARN 1 상태 유지. MFA 기능 스위치 비활성 유지.


## 2026-12-05 신규 취소 경합·문의 권한 게이트 시험

- Actions **47461519525** 성공: MFA Node.js 단위시험 **60/60**, Chromium 320/390/1440px 및 관리자 브라우저 회귀 **23/23** 성공. 추가 시나리오 `mfa_enroll_pending_cancel`은 서버의 인증수단 등록·삭제 응답을 각각 지연시켜 로그인 세션이 **삭제 완료 전에는 유지되고 삭제 후에만 종료되는지** 확인한다.
- 사용자 직접 취소 시 `tools/mfa-panel.mjs`가 등록 요청 완료·미검증 factor 정리 결과를 순서대로 기다리게 수정. 강제 로그아웃·세션 만료 또는 통신 두절에서 서버 정리 성공을 보장하는 기능은 아니므로 운영 복구 절차 유지.
- Actions **47461662999** 성공: PostgreSQL 17 격리 RLS 시험에 문의 관리 권한 5개 경로 추가. 비인증 접근 차단, AAL1 문의 담당자 읽기/쓰기 차단, AAL2 문의 담당자만 기존 권한 범위 안에서 읽기/쓰기, AAL2 비담당 editor 차단, AAL2 owner 권한 유지, 원래 permissive 정책 보존 및 롤백 확인.
- `cms/contact-admin.js`는 **기존 CMS 로그인 세션을 공유**한다. 다만 문의 담당자 권한은 `osr_private.can_contact()`로 따로 검사하므로 AAL2 정책을 적용하려면 해당 역할검사와 함께 검증해야 한다. 별도 Supabase Auth 세션이라는 과거 설명을 바로잡았다.
- 운영 `osr_private.role_for_current_user()` 함수는 `SECURITY DEFINER`·빈 search_path·자기 JWT 계정 역할 조회 구조다. 현재 anon의 스키마 USAGE·함수 EXECUTE 권한도 확인되므로 최소권한 축소의 영향 및 RLS 의존성을 검토할 것. 이 결과만으로 실제 취약점 또는 권한 상승이 증명된 것은 아니다.
- 실서비스 관리자 1명, MFA verified 0, unverified 0, 유출 비밀번호 방지 WARN 1 등 보안 승인 차단조건 유지. 운영 Auth/DB/RLS 변경 없음.


## 2026-12-05 MFA 등록 화면 권한검증 추가

- 취약 가능성: MFA 등록 메뉴를 `role==='owner'`인 경우에만 노출하더라도, JS 모듈을 직접 호출할 때 내부 역할 검사가 없다면 등록 화면에 접근할 수 있다.
- 조치: `cms/mfa-backup.mjs`에서 서버 RLS가 확인한 `osr_admins?select=role&role=eq.owner&limit=1` 결과로 owner 여부를 검사한다. 등록 실행 직전 한 번 더 검사하며 현재 로그인 세대 번호도 고정하여 재로그인/로그아웃 경합을 차단한다.
- 브라우저 시험: 비관리자 직접 모듈 호출(초기/예비 각각), 등록 UI가 열린 뒤 owner 회수(초기/예비 각각), AAL 상태 미충족 시 차단을 검증한다.
- 범위: **CMS UI가 소유자에게만 등록 절차를 제공하는 방어선**이다. Supabase Auth 서비스 자체의 MFA 등록 권한과 게시물·문의 데이터 RLS를 변경하지 않는다.
- Actions 47462937572에서 신규 권한 검증 브라우저 시험이 성공했다. MFA 운영 설정은 계속 비활성 상태이다.

- 2026-12-05 Actions **47462937572** 실제 검증 성공: Node MFA 60/60, 관리자 인증 회귀 23/23, RLS owner 사전검증 및 등록 직전 재확인, 직접 호출·권한 회수 시 초기/예비 등록 차단, Chromium 320·390·1440px 통과. 이 결과는 가상 Auth/DB 응답 기반이며 운영 계정 등록 또는 실서비스 MFA 활성화 증적은 아니다.
