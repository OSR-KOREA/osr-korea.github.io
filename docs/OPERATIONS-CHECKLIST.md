# OSR 운영 정기점검표
## 배포 시
- 변경 범위, 커밋, GitHub Actions 결과 확인.
- 사이트맵 및 404, 버전 표기, 내부 링크, 이미지, 모바일 메뉴 확인.
- OSR과 RE:CARE 연결 및 HTTPS 확인.
- 실패 시 마지막 정상 커밋과 비교하고 필요한 변경만 되돌린다.
## 매월
- 관리자 권한 및 불필요한 계정 점검.
- Supabase 보안 Advisor 및 RLS 정책 점검.
- 문의 미처리 현황, 개인정보 파기 이력, 백업 정책 점검.
- 접근성 및 성능 보고서 검토, 주요 콘텐츠 최신성 확인.
- RE:CARE 가상 데이터로 등록·지원·자원·백업 복원 시험.
## 운영 전 승인 필요
- 관리자 MFA 등록 및 실제 로그인 검증 후 강제 여부 결정.
- 유출 비밀번호 차단 설정 확인.
- 개인정보 보유기간 및 자동 파기 승인. 실제 삭제 전 검증.
- RE:CARE 실데이터 처리 전 서버 인증·인가, 기관별 데이터 격리 및 개인정보 보호체계 구축.
## 증적
- OSR Actions: https://github.com/OSR-KOREA/osr-korea.github.io/actions
- RECARE Actions: https://github.com/OSR-KOREA/RECARE/actions
- RECARE 기능 12/12 통과: 47444883828.
- 점검 결과는 날짜, 담당자, 커밋, 결과, 조치기한으로 기록한다.
