# OSR 홈페이지 V1.5.1 운영 기준

## 공지사항
관리자는 notices/notices.json을 GitHub에서 편집하여 승인된 공지만 등록한다. 항목은 id(영문 소문자·숫자·하이픈, 고유), title, category, date(YYYY-MM-DD), body(일반 텍스트), status("published"), pinned(선택), links(선택, {label,href} 배열)로 구성한다. 현재 공개 공지는 0건이다. 편집 후 JSON 유효성, 오탈자, 공개 권한, 링크 확인 후 커밋하고 Pages 배포를 확인한다. **공개 저장소이므로 초안·개인정보·비공개 문서는 절대 넣지 않는다.** 게시물 직접 등록 UI와 별도 로그인은 제공하지 않는다. 상세 링크는 /notices/?id=게시물ID 형태다.

## 공통 관리
site-menu.json이 메뉴 원본이고 tools/sync-menu.mjs가 정적 페이지의 메뉴를 동기화한다. site-common.css가 공통 하위 메뉴·접근성·공지 UI를 관리한다. site.css는 기존 디자인, site-nav.js는 메뉴 동작을 관리한다. 페이지별 고유 CSS와 기존 콘텐츠는 유지한다. 공통 변경 후 스크립트를 실행하고 diff를 검토한다.

## 배포
GitHub main 브랜치, Pages 기존 방식 유지. 기존 행사 데이터(events/events-data.js), 저술 이미지, RECARE 별도 저장소에 변경을 가하지 않는다. CHANGELOG.md에 변경사항을 기록하고 배포 성공과 공개 페이지를 확인한다. 오류 시 GitHub revert로 원복한다.
