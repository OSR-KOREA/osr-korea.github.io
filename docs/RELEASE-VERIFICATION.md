# OSR V1.8.0 통합 검증 기록

기준일: 2026-12-05 KST. 아래는 확인된 개별 실행 증적이며 최종 배포 승인서가 아니다.

| 검증 | 결과 | 증적 |
|---|---|---|
| OSR 브라우저·관리자·검색 | 150/150, 9/9, 6/6 | Actions 47445078076 |
| OSR 접근성 | 58개 조합 위반 0 | Actions 47445879244 |
| OSR 성능 | 홈 92, LCP 3.31초; 자료실 99; 문의 100 | Actions 47445879244 |
| RECARE 기능·접근성 | 12/12, 10개 조합 위반 0 | RECARE Actions 47445496249 |
| 파기 조건식 | 7개 조건 통과, 실제 삭제 미실시 | 기존 SQL 읽기 전용 시험 |

## 미완료 및 승인 조건
- 최신 30개 footer 버전 전수검사 및 반복 Lighthouse 결과 확인.
- 운영 도메인과 RECARE 연결 최신 재검증.
- 관리자 MFA 등록 및 실제 로그인, 유출 비밀번호 차단 설정 확인.
- 개인정보 보유기간 승인 및 파기 실행 검증. 자동 파기 미활성화.
- RECARE는 모의훈련 전용이며 실제 개인정보 및 다중 기기 운영 불가.
- 수동 접근성 및 현장 사용자 검증 별도 필요.

## 운영 자료
- [정기점검표](OPERATIONS-CHECKLIST.md)
- [관리자 및 장애 대응](ADMIN-OPERATIONS.md)
- [RECARE 운영 안전 기준](https://github.com/OSR-KOREA/RECARE/blob/main/docs/OPERATION-SAFETY.md)

## 성능 정밀 측정 및 개선
- Actions 47446496903: 각 페이지 3회, 총 9회. 홈 LCP 중앙값 3.305초, 자료실 1.805초, 문의 1.729초. 접근성 58개 조합 위반 0.
- 홈 CSS 6개를 원래 순서대로 assets/home-bundle.css에 통합. 원본 유지, 홈에서만 적용.
- tools/qa-home-css.py로 원본 일치 확인. 수정 시 --fix로 재생성하고 index.html 캐시 버전을 갱신한다.
- 개선 후 LCP 및 화면 회귀시험 결과 확인 전 성능 향상 확정 금지.

## CSS 통합 후 회귀검증
- Actions 47447011039 성공: CSS 원본 일치, footer 불일치 0, 브라우저 및 관리자 9/9, 검색 6/6 통과.
- Actions 47447042517 성공: Google/Cloudflare DNS, TLS 1.3, apex/www/기존 주소 canonical 응답 정상. 인증서 만료 2027-03-04 UTC.
- CSS 통합 후 반복 Lighthouse 결과는 별도 확인 필요.
