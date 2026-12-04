# OSR 서울 Supabase 초기 구축 기록

기준일: 2026-12-04 KST. OSR 전용 `osr-platform`, Seoul(ap-northeast-2), 프로젝트 ref `syohgtdbntagcrazvrda`. 기존 도쿄 프로젝트 및 sosayouth를 사용하지 않는다.

## 실제 DB 적용
- `cms/schema.sql` → `osr_cms_baseline` (20261204005354)
- `cms/contact-schema.sql` → `osr_contact_baseline` (20261204005402)
- `cms/portal-schema.sql` → `osr_portal_baseline` (20261204005408)
- `osr_harden_rls_trigger_execution`: 자동 RLS 이벤트 트리거 함수의 불필요한 외부 실행권한 제거. SQL: `revoke execute on function public.rls_auto_enable() from public, anon, authenticated;` (해당 함수가 존재하는 프로젝트에서만 적용).
- public OSR 테이블 9개, 모두 RLS 활성화. Storage `osr-media` 비공개, JPEG, 2MiB 제한.
- Security Advisor 경고 2건 발견 후 권한 보완 및 재검사: 0건. Performance Advisor: auth RLS initplan 4건, 복수 permissive SELECT 정책 1건, 미사용 인덱스 정보 5건. 운영 데이터 축적 전 인덱스 삭제하지 않음.
- SQL 트랜잭션에서 가상 계정/게시물/문의로 anon, 비인가 authenticated, editor, 지정 contact staff, owner의 접근 격리와 비인가 쓰기 거부·문의 상태 변경을 시험(PASS). 롤백 후 실제 인증 사용자·관리자·게시물·문의·감사이력·문의이력 0건 확인. 실제 Auth 로그인, API 호출, 브라우저, Storage 업로드 검증과 구분한다.
- 신규 publishable key 존재 확인; 공개 설정 파일은 아직 공란. 서버 비밀키는 저장소에 기록하지 않는다.

## 활성화 전 남은 과제
1. Dashboard Auth에서 공개 가입 및 익명 가입 차단을 확인하고 실제 승인된 운영진 사용자 생성/초대. 첫 owner UUID를 콘솔에서 확인한 뒤 권한 부여. 문의 담당자는 별도 승인 및 권한 부여. 실제 관리자 계정은 아직 0개.
2. 관리자/비인가 실제 로그인, 공개 API/비공개 데이터 차단, CRUD/이미지 서명·업로드, 감사기록/백업/동시 수정 및 브라우저 검증 후 공개 URL 및 publishable key를 config.js에 적용. 테스트와 공개 활성화는 구분한다.
3. 개인정보 처리방침 승인, Turnstile 및 이메일 서비스와 서버 비밀 설정, Edge Functions·스케줄·테스트 발송 검증 후 문의/통계 활성화. 자동 파기 예약 금지(보유기간 및 승인 전).
4. RE:CARE는 독립 저장소의 localStorage 기반 가상훈련으로 유지. 실제 개인정보의 중앙 저장·이관 금지; 별도 프로젝트와 인증·기관/대피소/부스 단위 접근제어 설계 검토.
5. 도메인 DNS/HTTPS는 독립 확인 후 대표 주소 변경. 이 작업에서 CNAME/DNS는 변경하지 않음.

참조: [CMS](CMS-V1.6.0.md), [문의](CONTACT-V1.7.0.md), [포털](PORTAL-V1.7.1.md).
