# OSR Supabase MFA RLS 적용 영향분석 (운영 적용 전 초안)

기준일: 2026-12-05 · 검토 방식: **운영 DB 읽기 전용 정책 확인 + 격리 데이터베이스 재현시험**  
현재 결과: **운영 RLS 변경 없음 / 실제 인증 앱 등록 0건 / 관리자 계정 1개**

## 1. 운영 현황

현재 `public` 스키마의 OSR 테이블 9개 모두 RLS가 활성화돼 있으며, 기존 정책들은 permissive 방식이다. Storage `storage.objects`에는 OSR 미디어 관련 정책 3개가 있다.

주의: API 응답에서 클라이언트 인증 성공을 표시하는 것만으로 AAL2 권한통제를 보장하지 않는다. **서버가 검증한 AAL2 JWT + 기존 기관 역할권한 + restrictive RLS 정책의 교집합**을 확인해야 한다.

## 2. 업무 유형에 따른 적용 단계

| 적용단계 | 대상 | 현재 정책 | AAL2 정책 사전검증 |
|---|---|---|---|
| 1차 | `osr_posts` | 익명 공개열람, 인증 사용자 게시물 읽기/쓰기 | 공개 자료 열람 유지, 비공개·초안 및 INSERT/UPDATE/DELETE만 AAL2 |
| 1차 | `osr_admins` | 본인·최고관리자 조회, editor 권한 부여/삭제 | 관리자 권한 조회·변경 시 AAL2; **첫 factor 등록 가능성 확보 후 적용** |
| 1차 | `osr_audit` | owner/editor 조회 | 인증 관리자 AAL2에서만 감사기록 접근 |
| 1차 | `osr_daily_views`, `osr_purge_log` | owner 조회 | 기존 owner 권한 + AAL2 |
| 2차 | Storage `osr-media` | 게시된 사진의 공개 읽기, 인증 관리자 읽기/업로드 | **공개 이미지 유지**, 미공개 관리자 이미지 접근과 업로드만 AAL2 |
| 별도 검증 | `osr_inquiries`, `osr_contact_history`, `osr_contact_outbox`, `osr_contact_staff` | CMS 인증 세션 공유, 별도 문의 담당자 권한 `can_contact()` | **담당자 권한과 AAL2 교집합 검증 전 변경 금지** |

### 1차: 콘텐츠 관리자

- 현재 `cms/admin.js`는 MFA를 켰을 때 비밀번호 로그인 → factor 확인/OTP 인증 → `osr_admins` 조회 순서다.
- 그러나 최초 인증 앱 등록은 아직 AAL1 상태에서 최고관리자 권한을 읽어야 한다. `osr_admins`를 AAL2로 먼저 제한하면 최초 인증 앱 등록 메뉴로 진입할 수 없다.
- 검증된 인증 앱 2개와 분실 복구 절차를 확보하고, 로그인·편집·감사열람 회귀시험을 통과한 이후 제한정책을 적용한다.
- `osr_posts` SELECT 제한은 **공개 게시물**(기존 공개 조건에 해당)과 **관리자 전용 게시물**을 구분해야 한다. authenticated 전체 SELECT를 무조건 AAL2로 제한하지 않는다.
- `osr_admins` 기존 권한부여/회수 정책은 보존한다. AAL2 조건으로 기존 역할검사를 대체하면 안 된다.

### 2차: Storage

확인된 `storage.objects` OSR 관련 정책:
- `osr_media_public_read`: `osr-media`에서 실제 공개 게시물 이미지에 연결된 파일만 익명·인증 사용자 열람
- `osr_media_staff_read`: 기존 owner/editor의 미디어 열람
- `osr_media_staff_insert`: 기존 owner/editor의 제한된 JPG 파일명 형식 업로드

**주의:** `storage.objects`에 해당 버킷을 한정하지 않은 `AS RESTRICTIVE` 조건을 추가하면 다른 버킷이나 업무 서비스까지 차단할 수 있다. 버킷 범위를 유지하고, 공개 이미지 여부를 먼저 검사한 뒤 미공개 이미지와 업로드에만 AAL2를 요구해야 한다. 현재 등록된 기존 read/insert 정책을 지우지 않는다.

### 별도 과업: 문의 관리

추가 소스 점검 결과, `cms/contact-admin.js`는 **별도의 Supabase 인증 세션을 생성하지 않는다.** `cms/admin.js`가 전달한 기존 CMS REST 인증 세션을 사용하며, 문의 관리 권한은 `osr_private.can_contact()`로 별도 판정한다. 해당 함수는 기존 최고관리자이거나 `osr_contact_staff`에 등록된 사용자인지 확인한다. 앞선 문서의 '별도 직원 인증경로' 표현은 부정확하여 정정했다.

따라서 MFA 제한 시에는 AAL2만 확인해서는 안 되며 **기존 문의 담당자 권한 + AAL2**를 동시에 검사해야 한다. `cms/config.js`의 문의 기능이 비활성 상태인 현 시점에 실제 문의 관리자 계정으로 로그인을 검증하지 않았으므로, 네 개 문의 테이블의 운영 RLS 변경은 별도 승인 전까지 금지한다.

## 3. 적용 전·후 최소 검증 매트릭스

| 역할/상태 | 공개 게시물·이미지 | 비공개 게시물 | 콘텐츠 등록·수정 | 관리자 권한·감사 | 문의 접수·처리 |
|---|---|---|---|---|---|
| 방문자(anon) | 기존대로 허용 | 차단 | 차단 | 차단 | 공개 접수 기능은 별도 정책 유지 |
| 관리자 AAL1 | 기존대로 허용 | 차단 목표 | 차단 목표 | 차단 목표 | **현재 문의 흐름 별도 유지** |
| 편집자 AAL2 | 기존 공개 조건 유지 | 기존 editor 권한에 따라 | 기존 editor 권한에 따라 | 기존 editor 권한에 따라 | 기존 문의 권한을 임의 확대하지 않음 |
| 최고관리자 AAL2 | 기존 공개 조건 유지 | 기존 owner 권한에 따라 | 기존 owner 권한에 따라 | 기존 owner 권한에 따라 | 기존 문의 권한 유지 |

## 4. 실행과 롤백

1. 현행 정책 DDL, `pg_policies`, GRANT, Storage 정책, RLS 상태를 백업하고 승인된 테스트 공간에 재현한다.
2. `tools/qa-mfa-rls.sql`과 `tools/qa-mfa-storage.sql`의 PostgreSQL 17 임시 데이터베이스 격리시험을 통과시킨다.
3. 실제 인증 앱 2개와 각 기기 재로그인, AAL2 JWT 교체, 편집 기능·사진업로드·공개 열람 복합 시험을 완료한다.
4. 최초 1개 계정만 존재할 때 서버 측 강제를 적용하지 않는다. 비상 관리자 및 장애복구 절차를 승인받는다.
5. 승인된 유지보수 창에서만 단계별 배포한다. 각 단계 후 비로그인 공개열람과 관리자 기능을 점검한다.
6. 장애 발생 시 **새로 추가한 restrictive 정책만** 승인된 절차로 롤백한다. 기존 permissive·역할 정책은 삭제하거나 임의 완화하지 않는다.

운영 DB에 실행할 DDL은 별도 검토·승인 후 준비한다. 이 문서는 SQL 실행 지시서가 아니며 자동 실행·스케줄하지 않는다.

## 5. 현재 차단조건

- [ ] 운영 최고관리자 2개 기기 인증 앱 등록 및 독립 재로그인
- [ ] 분실·장애 복구 담당자와 역할 승인
- [ ] `auth_leaked_password_protection` 보안 경고 해결 또는 별도 예외 승인
- [ ] Storage 공개 이미지·비공개 이미지·업로드 RLS 격리시험
- [ ] 문의 관리 별도 MFA 인증 연계 및 회귀시험(해당 정책 적용 전)
- [ ] 운영·보안 담당자의 정책 적용 및 롤백 승인

참고: [Supabase MFA 공식 가이드](https://supabase.com/docs/guides/auth/auth-mfa) / [OSR 보안 승인 체크리스트](SECURITY-ACCEPTANCE.md) / [MFA 복구 검증서](MFA-RECOVERY-DRILL.md)

## 6. 저장소 격리시험 및 운영 정책 분석 증적

- Actions **47460834398** 통과. 독립 PostgreSQL 17에서 기존 `tools/qa-mfa-rls.sql`과 신규 `tools/qa-mfa-storage.sql` 모두 성공, 각각 트랜잭션 `ROLLBACK`.
- 익명 방문자: OSR 공개 게시물에 연결된 이미지 열람 유지, 비공개 이미지 접근 불가
- AAL1 인증 사용자: 공개 이미지와 **다른 버킷** 기존 접근 유지, OSR 초안 이미지 조회 및 `osr-media` 업로드 차단
- AAL2 인증 사용자: 기존 owner/editor 허용정책 범위에서 초안 이미지 조회 및 원래의 UUID 기반 JPG 경로 규칙에 따른 업로드 가능
- `storage.objects`의 기존 5개 permissive 격리 정책 보존을 확인했으며, 테스트용 다른 버킷 접근도 제한되지 않음을 확인했다.
- Storage 및 콘텐츠 RLS 검사 모두 **가상 정책·가상 데이터** 재현시험이다. 운영 프로젝트에는 정책을 생성하거나 변경하지 않았다.

2026-12-05 운영 읽기 전용 재진단에서는 미래 일자에 공개 예정인 공지와 그 이미지가 모두 0건이었다. 향후 공개예약 공지의 이미지 접근은 게시물 RLS와 Storage 정책이 동일한 공개 조건을 충족하는지 별도 확인한다.

## 7. 문의 기능 및 권한 함수 정밀점검 (2026-12-05)

- 소스 확인: `cms/contact-admin.js`는 CMS `rest` 함수를 전달받는 **동일 세션·별도 권한 흐름**이다. 별도 Auth 세션이라는 이전 설명을 정정한다.
- Supabase `pg_policies` 읽기 전용 점검: `osr_inquiries` SELECT/UPDATE, `osr_contact_history` SELECT, `osr_contact_outbox` SELECT는 기존 `osr_private.can_contact()` 조건에 의존하며, `osr_contact_staff` SELECT는 본인 또는 owner 확인 조건을 사용한다.
- `osr_private.can_contact()`: `SECURITY DEFINER`, 빈 `search_path`, authenticated EXECUTE 허용, anon EXECUTE 불허. 함수는 현재 JWT 사용자 ID를 기준으로 owner 또는 contact_staff 여부를 확인한다.
- `osr_private.role_for_current_user()`: `SECURITY DEFINER`, 빈 `search_path`, 현재 사용자 ID의 역할만 반환한다. 다만 `anon`에도 스키마 USAGE와 함수 EXECUTE가 부여돼 있어 **최소권한 관점에서 권한 축소 영향검토가 필요**하다. 이것만으로 권한 상승이나 정보 노출이 확인된 것은 아니다. 실서비스 권한은 임의 변경하지 않았다.
- 별도 SQL 격리시험 `tools/qa-mfa-contact.sql`: 공개 방문자, AAL1 문의 담당자, AAL2 문의 담당자, AAL2 일반 편집자, AAL2 owner를 구분하고 기존 권한 조건과 미래 AAL2 제한정책의 교집합을 검사한다.
- GitHub Actions **47461662999 성공**: PostgreSQL 17에서 위 다섯 가지 문의 권한 분기와 기존 permissive 정책 보존·전체 ROLLBACK 검증 완료. *실제 운영 정책 적용은 별도 승인 전까지 금지한다.*
- 문의 데이터 수집·접수는 별도 운영 경로가 포함될 수 있어, DB 내부의 문의 열람·수정 격리시험 통과만으로 실제 대외 문의 접수/이메일 발송까지 검증됐다고 주장하지 않는다.
