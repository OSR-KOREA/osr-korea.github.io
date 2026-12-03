
# OSR V1.7.0 문의 및 협력 제안
대외 소통 담당 조상일 강사. 사용자가 지정한 이메일은 서버 Secret OSR_CONTACT_TO에만 설정한다. 모든 문의 비공개; 회원가입 없음. 이메일에는 접수번호·유형·관리자 링크만 포함. SMS/카카오톡 미연동.

## 활성화 전 필수
1. sosayouth 및 RE:CARE와 분리된 OSR 프로젝트 확보. cms/schema.sql 적용 및 검증 후 cms/contact-schema.sql 적용. 최고관리자 및 조상일 강사 Auth 초대/생성. 조상일 계정 UUID를 osr_admins(editor), osr_contact_staff에 등록. 일반 가입·익명 가입 금지. 콘텐츠 관리자에게 문의 열람권 자동 부여 금지.
2. 개인정보 처리방침 승인: 수집 목적·항목·보유기간·처리위탁·국외 이전 여부 및 법적 근거. 현재 화면 안내는 초안. 처리 완료 후 90일 이내 파기 원칙 승인 후 실제 파기 작업을 별도로 설정. 장기 미처리 검토. FK cascade로 문의 삭제 시 알림·이력 삭제. 백업 보유기간 관리. 민감정보 접수 금지.
3. Cloudflare Turnstile 위젯 허용 hostname osr.co.kr, www.osr.co.kr, 필요 시 osr-korea.github.io. Resend 발신 도메인 및 주소 검증(SPF/DKIM, DMARC 검토), 기존 웹 A/CNAME 변경 금지. 비용 및 약관 확인.
4. Edge Function osr-contact 배포 verify_jwt=false. Secrets: OSR_SERVER_KEY(OSR 전용 sb_secret_ 키), TURNSTILE_SECRET, RESEND_API_KEY, OSR_CONTACT_TO(사용자가 지정한 이메일), OSR_CONTACT_FROM(검증 발신주소), OSR_WORKER_SECRET(무작위 32자 이상), OSR_CONTACT_ENABLED(false로 시작). Supabase Cron/Vault에서 5분 간격 POST, Origin 없이 x-osr-worker-secret 헤더로 호출. 비밀값 로그/SQL/공개 저장소 노출 금지. 실제 발송 전 승인된 테스트 수신자 사용.
5. 테스트 환경에서 전체 검증 후 OSR_CONTACT_ENABLED=true, cms/config.js contactEnabled=true 및 turnstileSiteKey(공개키) 설정. 현재 양쪽 비활성화. 실제 발송 서비스 가입·비용 결제 없음.

## 처리
원자적 접수 및 알림 큐 생성 → 즉시 이메일 발송 시도 → 실패 시 5분 주기 worker 재시도(최대 5회) → 미응답/처리중 24시간 경과 후 1회 재알림(스케줄러 설정 필요). sent는 공급자 API 수락이며 실제 수신과 다름. 요청 UUID와 이메일 Idempotency-Key로 중복 완화(공급자 보장기간 초과 시 중복 가능). 영구 실패 관리자 수동 처리. 답변은 별도 이메일로 진행 후 상태/이력 기록. 담당자별 자동 배정, 직접 답변 발송, 수신자 변경 UI는 추후 과제. 답변 직전 이미 발송 중인 재알림은 취소되지 않을 수 있음.
## 검증
비인가 DB 읽기/쓰기 거부, 일반 editor 문의 차단, owner 및 지정 staff 허용, CAPTCHA/동의/길이/중복 접수, 실제 이메일 수신과 스팸함, 실패 복구와 재알림, RLS 및 보안 advisor, 개인정보 파기, 모바일/PC 화면, 기존 RE:CARE 회귀. 실제 데이터 및 메일은 시험 전 승인. SQL 적용·서버 배포·실제 이메일 발송 모두 미실시.
