# OSR 홈페이지 장애 대응 및 복구 영향 미리보기 운영 절차

작성일: 2026-12-06(KST)  
공식 홈페이지: https://osr.co.kr/  
저장소: OSR-KOREA/osr-korea.github.io (main)  
별도 시스템: https://osr-korea.github.io/RECARE/

## 1. 목적과 원칙

장애 발생 시 **과거 복구 후보 커밋과 현재 운영 소스의 변경 범위**를 먼저 확인하고, 관리자 승인 및 품질검증을 거쳐 복구 여부를 결정하기 위한 절차다.

- 도구는 Git 커밋·조상 관계·변경 파일명 및 유형만 읽는다.
- **Git 파일, 브랜치, 배포, 데이터베이스, DNS 및 외부 서비스 설정을 수정하지 않는다.**
- 복구 후보는 자동으로 추천하거나 정상 배포로 판정하지 않는다. 실제 정상 운영 이력이 있는 커밋을 담당자가 별도로 선정한다.
- 파일 내용·액세스 토큰·방문자 IP·개인정보를 추출하지 않고, 파일 경로·분류·변경 유형만 보고한다.
- 별도 RE:CARE 저장소, Supabase 데이터·별도 운영환경은 본 도구의 검증·복구 대상이 아니다.

## 2. GitHub Actions에서 복구 영향 분석

1. [OSR rollback impact preview](https://github.com/OSR-KOREA/osr-korea.github.io/actions/workflows/osr-rollback-preview.yml)를 연다.
2. **Run workflow**에서 실행 브랜치를 반드시 **main**으로 선택한다.
3. candidate_sha에 운영자가 과거 배포 기록과 QA 통과 기록을 확인한 **전체 40자리 Git 커밋 SHA**를 입력한다. 태그·브랜치명·축약 SHA는 허용하지 않는다.
4. 실행 결과에서 preview 작업 성공 여부 및 Step Summary를 확인한다.
5. 아티팩트 osr-rollback-preview의 JSON·Markdown 보고서를 점검 기록에 첨부한다(보관 설정 30일).
6. 후보 SHA가 현재 체크아웃 HEAD의 조상이 아니거나, Git 이력이 부족하거나, 입력이 잘못되면 실패 처리한다. 임의의 SHA로 우회하지 않는다.

**최소권한:** Actions는 contents: read 권한만 사용한다. 전체 이력 조회를 위해 fetch-depth: 0, Git 자격정보 저장 방지를 위해 persist-credentials: false로 설정한다. 출력 파일은 Actions 임시 디렉터리에만 기록한다.

## 3. 보고서 판정 기준

| 보고서 항목 | 의미 | 실무 조치 |
|---|---|---|
| REVIEW_REQUIRED | 후보와 현재 소스 사이 변경 파일 존재 | 범위 검토 및 운영 승인 |
| NO_CHANGES | 파일 변경 없음 | DNS·외부 서비스 등 다른 장애 원인 점검 |
| extra_review | CMS, 관리자 영역, 도메인·SEO, 배포설정 등 | 보안·권한·배포 영향 중점 검토 |
| candidate_proven_healthy=false | 후보가 실제 정상 운영되었다는 자동 증거 없음 | 이전 Actions 결과와 운영 상태 별도 확인 |
| 명령 실패 | SHA 오류, 이력 누락, HEAD 불일치, 비조상 커밋 등 | 후보 선정 및 체크아웃 상태 재검토 |

보고서 schema v2는 기존 변경 방향과 전체 복구 시의 역방향 영향을 구분한다. `change`는 후보→현재, `rollback_change`는 현재→후보 기준이다.

| 기존 변경 | 전체 복구 영향 | 의미 |
|---|---|---|
| A | D | 후보 이후 추가된 파일은 복구 시 제거 대상 |
| D | A | 후보 이후 삭제된 파일은 복구 시 복원 대상 |
| M | M | 수정 내용의 역방향 변경 검토 |
| T | T | 파일 유형의 역방향 변경 검토 |

실제 부분 복구 PR의 변경 범위와 일치한다고 가정하지 않는다. 복구 명령은 자동 생성·실행하지 않는다. JSON·Markdown 출력은 체크아웃 외부의 새 파일만 허용하며 기존 파일을 덮어쓰지 않는다. 재실행 시 새로운 출력 경로를 지정한다. 출력 실패 시 불완전한 보고서가 남을 수 있으므로 두 파일 및 실행 성공 상태를 함께 확인한다.

### 복구 후보의 배포 증빙 연결 기준

공개 운영점검 보고서 schema v3는 40자리 GitHub 실행 SHA와 실제 체크아웃 HEAD의 일치, main 대상 여부, Actions 실행 ID 및 실행 시도를 확인한다. 누락·불일치이면 다섯 검사에 성공 로그가 있어도 통합 판정은 FAIL이다.

복구 후보를 검토할 때 해당 SHA의 운영점검 보고서와 실제 Actions 실행 페이지에서 성공 여부, 실행 시각, 실행 ID 및 시도를 교차 대조하고, 후보 커밋과 연결된 PR 품질검사·병합 이력도 함께 보존한다. 과거 schema v2 보고서는 자동으로 v3 증빙으로 승격하지 않는다. 이 정보는 실행 이력의 연결 기준이며 보고서의 진위를 독립적으로 인증하거나 과거 배포의 지속적인 정상 상태를 보장하지 않는다. 복구 도구의 candidate_proven_healthy 값은 계속 false이며, 승인권자의 판단을 대체하지 않는다.

## 4. 사고 대응의 실제 업무 단위

| 단계 | 담당 업무 | 승인·증빙 |
|---|---|---|
| ① 장애 발견 | HTTPS·DNS·공개 경로·RE:CARE 연결·외부 DB 등을 분리해 영향 확인 | 운영점검 실패, 발생 시각 |
| ② 원인 파악 | GitHub Pages 배포 사고인지 외부 시스템 장애인지 구분 | 원인 및 영향 범위 기록 |
| ③ 복구 후보 선택 | 정상 운영 실증과 Actions 통과를 확인한 SHA 선정 | 기준 SHA와 당시 Actions URL |
| ④ 영향 미리보기 | Read-only 분석 실행, 변경 파일 분류 및 위험도 확인 | JSON·Markdown 보고서 |
| ⑤ 운영 승인 | 복구 범위·개인정보·보안·비용·역호환성 확인 | 운영 승인자 및 검토 이력 |
| ⑥ 수정 PR 제작 | 현재 main에서 새 복구 브랜치를 만들고 승인된 변경만 적용 | PR 변경파일과 리뷰 |
| ⑦ 품질검증 | integrity · osr-policy-check · browser · audit 4개 검사 통과 확인 | 각 GitHub Actions 성공 |
| ⑧ 재배포 후 확인 | 운영 홈페이지의 파일 정합성, 공개 경로, SEO·404·연계 링크 검증 | 새 운영점검 통과 및 사고 종료 |

현행 운영 점검 기준은 정적 파일 41개, 공개 페이지 29개, 링크·정적 자원 78개 수준이지만 홈페이지 변경에 따라 달라질 수 있다.

## 5. 로컬 실행 예시

전체 Git 이력이 있는 체크아웃에서 복구 후보 SHA와 현재 HEAD SHA를 확인하고, 저장소 외부 디렉터리에 결과를 저장한다.

    git rev-parse HEAD
    python3 tools/preview-rollback.py --candidate FULL_40_CHARACTER_APPROVED_SHA --current FULL_40_CHARACTER_HEAD_SHA --json /tmp/osr-rollback.json --md /tmp/osr-rollback.md

이 명령은 읽기 전용 비교만 수행한다. git reset --hard, 강제 푸시, 자동 브랜치 덮어쓰기, 실제 배포 및 데이터 복구·삭제는 수행하지 않는다.

## 6. 검증 범위와 한계

- 자동시험은 격리된 임시 Git 저장소에서 SHA 거짓 입력, 서로 다른 브랜치, HEAD 불일치, 파일 분류, 파일 내용 비노출 및 워크트리 변경 없음을 검증한다.
- PR에서 자동으로 수행하는 비교는 PR 기본 커밋과 임시 체크아웃 HEAD의 **기능 검증**이지 실제 정상 배포 후보 선정이 아니다.
- 운영 담당자가 직접 GitHub Actions 수동 실행을 선택해야 하며, 장애를 감지해 스스로 복구하거나 메시지를 보내는 상시 서비스가 아니다.
- GitHub 브랜치 보호의 실제 강제 병합 차단은 아직 별도 관리자 승인 과제다. [운영 승인 이슈 #3](https://github.com/OSR-KOREA/osr-korea.github.io/issues/3)를 참고한다.

관련 지침: [운영점검 및 사고 대응](OPERATIONS-MONITORING.md), [PR 변경검증](PR-RELEASE-VALIDATION.md), [브랜치 보호 적용 준비](BRANCH-PROTECTION-READY.md).
