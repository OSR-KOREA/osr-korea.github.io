# OSR 메인 화면 반응형 히어로 이미지·LCP 최적화

검증 기준일: 2026-12-05 (KST)  
적용 서비스: https://osr.co.kr/  
목적: 메인 첫 화면의 시각적 일관성을 유지하면서 모바일 LCP 후보 이미지의 전달량 감소

## 변경 전 기준
- 기존 `/assets/photos/geumgang-sejonbong.webp`: 1800×600px, 208,600바이트.
- 기존 홈페이지는 기기 해상도와 무관하게 1800px 이미지를 `preload`하고 `img.src`로 사용.
- 최종 이전 메인 Lighthouse 비교 기준: [Actions 47470533009](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47470533009), 모바일 실험실 3회 성능 점수 94·95·96, LCP 3,152·3,007·2,854ms(중앙값 약 3,007ms).
- CSS `home-bundle.css`의 렌더 차단 기여는 별도 잔여 과제이며 이번 변경에서 원본 CSS·디자인은 수정하지 않음.

## 실제 생성 자산

| 파일 | 크기 | 원본 대비 감소 | 화질(PSNR) |
|---|---:|---:|---:|
| `geumgang-sejonbong.webp` | 208,600B | 기준 | 원본 |
| `geumgang-sejonbong-960.webp` | 71,930B | 65.5% | 38.74dB |
| `geumgang-sejonbong-1280.webp` | 109,816B | 47.4% | 38.66dB |

- 소스 사진은 변경하지 않고 `tools/build-hero-responsive.py`로 2개 추가 크기를 생성. Pillow 11.3.0, WebP 인코딩 옵션 및 화질 검증을 고정.
- 원본 크기 1800×600인지 확인하고 리사이즈 참조 대비 PSNR 38.0dB 이상, 원본 대비 용량 감소를 통과해야 생성.
- 빌드: [Actions 47473897446](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47473897446) 성공, 반영 커밋 [061391f](https://github.com/OSR-KOREA/osr-korea.github.io/commit/061391f80e7e6e1a99a906720088fac9ccfabe17).

## 메인 페이지 반영
- HTML 메인 `img`에 `srcset` (960w·1280w·1800w), `sizes="100vw"`, `loading="eager"` 및 기존 `fetchpriority="high"` 반영.
- HTML `preload`에 같은 `imagesrcset`과 `imagesizes`를 제공해 고해상도 원본 중복 요청을 방지.
- 기존 이미지 대체텍스트, 원본 `src` fallback, `width/height`, CSS object-position 및 그라데이션 오버레이 유지.
- `tools/qa-home-image.py`는 실제 Chromium 390px DPR 2/3, 768px DPR 2, 1440px DPR 1에 대해 `currentSrc`·중복 네트워크 요청·가로 넘침을 검증.
- 운영 메인 페이지/이미지 응답: [Actions 47473974994](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47473974994) 성공. 라이브 내부 링크 및 정적 자원 78/78 통과(신규 이미지 2종 포함).

## 검증 판정 기준
- 브라우저 전수: sitemap 29개 페이지·404 × 5개 화면폭(150조합) 및 방문자·관리자 모의기능 회귀.
- 접근성: 사이트맵 29개 경로 × 390/1440px(58개 조합), axe 자동 위반 0.
- Lighthouse: 메인 모바일 3회, 점수뿐 아니라 LCP 중앙값을 **변경 전과 후** 비교. 실행 간 편차, 네트워크 모의조건, 사용자 현장 측정과의 차이 병기.
- 성능 개선은 이미지 **전송량 감소**와 LCP 실측 변화로 구분. PSNR은 화질 품질 하한이지 사용자의 주관적 시각적 동등성을 완벽히 증명하는 지표가 아님.

## 운영상 불변
- 공식 로고, 히어로 사진 장면·문구·레이아웃, 행사 실적, Supabase 운영 데이터와 권한, 관리자 MFA, RE:CARE는 이 작업에서 수정하지 않음.
- 별도 브라우저/기기 및 실제 방문자 네트워크 성능은 별도로 검증 필요.

## 최종 수용 결과 (2026-12-05)
- [브라우저 QA 47474008518](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47474008518): **성공**. 이미지 `srcset` 선택 4/4(DPR 2·3 모바일, DPR 2 태블릿, DPR 1 데스크톱), 각 경우 히어로 이미지 네트워크 1회만 요청, 가로 넘침 없음. 추가로 150개 화면 조합, 관리자 인증 모의시험, 연구자료실·검색, 방문자 동선 12개 그룹 및 검색·상세 9개 그룹 통과.
- [접근성·Lighthouse 47474008512](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47474008512): **성공**. 사이트맵 29개 × 모바일/PC 2개 = 58개 axe 자동검사 위반 0건.
- Lighthouse 메인 모바일 성능 점수 3회: 변경 전 **94·95·96**, 변경 후 **98·98·98**. 메인 LCP 변경 전 **3,152.4 / 3,006.6 / 2,854.3ms**, 변경 후 **2,402.8 / 2,402.8 / 2,405.1ms**. 중앙값 약 **3,006.6 → 2,402.8ms**, **약 603.8ms(20.1%) 단축**. CLS는 두 기준 모두 0.
- 같은 실행에서 연구자료실 성능 100·100·100, 문의 성능 100·100·100; 세 대표 경로의 접근성·모범사례·SEO는 모두 100.
- [실제 운영 도메인 47473974994](https://github.com/OSR-KOREA/osr-korea.github.io/actions/runs/47473974994): **성공**. 공개 파일 원본 일치 36/36(검사 대상 HTML·JS·기존 CSS), 공개 경로 내 링크·이미지 등 정적 자원 **78/78 정상**, 사이트맵 29개·404·SEO·RE:CARE 연결 확인. 신규 이미지 바이트 해시 자체는 이 36개 대상에 포함되지 않았으므로 정상 HTTP/이미지 로딩 확인과 동일하게 해석하지 않는다.
- 메인 CSS `home-bundle.css`의 Lighthouse 렌더 차단 지적은 **약 451~453ms**로 유지. 이번 작업의 이미지 최적화 성과와 향후 CSS 개선 과제를 구분한다.
- 성능 지표는 GitHub Actions의 로컬 HTTP 서버, Lighthouse 모바일 실험실 측정 3회의 결과다. 실제 `osr.co.kr` 방문자의 Core Web Vitals/INP 데이터와 같다고 단정하지 않는다.
