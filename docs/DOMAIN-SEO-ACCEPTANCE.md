# OSR 공식 도메인·검색엔진 메타데이터 검증 기록

검증 기준: 2026-12-05 (KST)  
공식 주소: https://osr.co.kr/  
검증 범위: GitHub Pages 정적 홈페이지, 공개 사이트맵 29개 페이지, 404 오류 페이지

## 1. 이번 조치

- `404.html`의 `og:url`, `og:image`, `twitter:image`를 `https://osr.co.kr` 기준으로 통일했다.
- `404.html`의 `noindex,follow` 설정 및 홈페이지 복귀 기능을 유지했다.
- **RE:CARE의 별도 주소 `https://osr-korea.github.io/RECARE/`는 의도된 외부 연결**로 보존했다. 모든 `github.io` 문자열을 무조건 제거해서는 안 된다.
- `tools/qa-domain-seo.mjs` 및 `.github/workflows/osr-domain-seo.yml`을 도입했다.

## 2. 검증 결과

| 자동검사 | 결과 |
|---|---|
| `robots.txt` 사이트맵 주소와 사이트맵 중복 여부 | 통과 |
| 사이트맵 29개 페이지의 canonical ↔ 실제 URL 일치 | 통과 |
| 29개 페이지의 `og:url` 및 `og:image` | 통과 |
| Twitter 공유 이미지와 OG 이미지 일치 | 통과 |
| 공유 대표 이미지의 로컬 파일 존재 | 통과 |
| 404 페이지 공유 정보 및 검색 색인 제외 | 통과 |
| 전체 Node.js 자동시험 | **31/31 통과** |

GitHub Actions 증적: https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47463340143

## 3. 이후 홈페이지 수정 시 준수사항

1. 새로운 공개 정적 페이지를 만들면 `sitemap.xml`에 `https://osr.co.kr/경로/`를 등록한다.
2. 해당 페이지의 `canonical` 및 `og:url` 값을 사이트맵 URL과 일치시킨다.
3. `og:image`와 `twitter:image`는 접근 가능한 `https://osr.co.kr/assets/...` URL로 표기한다.
4. 공개 페이지에는 의도하지 않은 `noindex`를 적용하지 않는다. 404 오류 페이지는 `noindex,follow`를 유지한다.
5. 프로젝트별 별도 서비스 주소, 특히 RE:CARE는 링크 목적지를 확인하고 유지한다.
6. 변경 후 `OSR domain and SEO metadata QA` 및 기존 OSR 포털·접근성/성능 워크플로 결과를 각각 확인한다.

## 4. 검증의 범위와 미완료 사항

- 이번 자동시험은 **저장소의 정적 HTML/사이트맵/이미지 참조의 정합성**을 검사한 것이며, 검색엔진의 실제 색인 완료 또는 카카오톡 공유 미리보기 캐시 갱신을 입증하지 않는다.
- 실제 HTTPS/DNS 배포 상태, 크롤러 반영, 구글·네이버 검색엔진 등록 등은 외부 서비스의 최신 상태와 별도 확인이 필요하다.
- OSR 관리자 MFA 기능 스위치, Supabase Auth, 운영 DB/Storage RLS, RE:CARE 저장소는 이번 SEO 작업으로 변경되지 않았다.
