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


## 5. 실제 운영 도메인 통합 스모크 검사 (2026-12-05)

정적 파일 정합성 검사만으로는 운영 DNS·HTTPS·실제 공개 파일 배포를 확인할 수 없어 별도 공개 네트워크 검사를 구축했다.

- `tools/qa-live-public.py`: 운영 `https://osr.co.kr`의 실제 HTTPS 연결 및 인증서, 사이트맵 29개 페이지의 canonical/Open Graph, `robots.txt`, 대표 PNG, 404 `noindex`, 별도 RE:CARE 홈페이지 접근을 직접 검사한다.
- `tools/qa-live-links.py`: 29개 공개 페이지의 `a[href]`, `img[src]`, `script[src]`, 스타일시트, 파비콘, `srcset`에서 공식 도메인 내부 링크를 추출하고 중복 제거 후 배포된 자원을 조회한다. 관리자 API/인증 엔드포인트 및 외부 서비스 링크는 접근하지 않는다.
- GitHub Actions `OSR live public deployment smoke`는 공개 HTML·CSS·JS·이미지 자원, 도메인 설정, 검사 코드의 변경 시 수행하도록 설정했다.
- Actions **47463723225 성공**: 실제 운영 HTTPS 접속, 29개 공개 페이지, 사이트맵·공유 이미지·404·RE:CARE 모두 통과.
- Actions **47463841664 성공**: 배포된 공개 페이지 29개에서 고유 내부 링크·이미지·정적 자원 72개를 추출하여 **72/72 정상 HTTP 응답** 확인. 공개 HTML 페이지 및 해당 페이지가 참조하는 same-origin 자원에 한정된 결과다.

**검사 범위의 한계:** 실제 브라우저에서 모든 버튼·폼의 동작을 보장하는 시험이 아니며, 외부 사이트 링크·민감한 관리자 API·데이터베이스 쓰기·문의 접수·RE:CARE 내부 사용자 흐름은 대상에서 제외한다. 기존 Playwright 및 MFA·RLS 검사를 별도로 유지한다.

연계: [운영 접속 검증 실행](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47463841664), [정적 SEO 31개 시험](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47463340143).


## 6. 최신 HTML 배포 일치 검증 강화

- `tools/qa-live-revision.py`를 추가해 운영 공개 페이지 29개 + 404 오류 페이지 1개, 총 **30개 HTML**의 SHA-256 해시를 현재 GitHub checkout 원본과 비교한다.
- CDN이나 GitHub Pages 배포가 늦어 현재 리비전과 일치하지 않으면 제한된 시간 동안 재검사한다. 계속 불일치하면 배포검사를 실패 처리한다.
- `.github/workflows/osr-live-public.yml`은 **HTML 리비전 일치 → 실제 HTTPS/사이트맵/OG/RE:CARE → 실제 내부 링크·이미지·CSS·JS** 순서로 자동검사한다.
- 공개 정적 HTML·CSS·JS 또는 `assets/**` 변경 시에도 실배포 검사를 다시 수행하도록 워크플로 트리거를 확대했다.
- GitHub Actions **47464022208 성공**: 30개 HTML 원본/실서비스 바이트 단위 일치, 29개 페이지 HTTPS/공유정보, 고유 내부 링크·정적 자원 72/72 통과.
- 제약: 공개 HTML의 원본 일치성만 직접 확인한다. CSS·JS 및 이미지가 현재 커밋과 바이트 단위로 동일한지까지는 이 단계에서 비교하지 않으며, 자원들에 대해서는 실제 HTTP 응답을 확인한다. 운영 Auth/RLS 및 RE:CARE 내부 데이터는 검증 대상이 아니다.
