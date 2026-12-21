# 3단계 오토파일럿 계획 (V1)

2026-12-18 사용자 요청("질문하지 말고 18:15까지 계속")의 남은 시간에 3단계(F10·F11·F12)를 진행.
기준: docs/product/functional-spec-v1.md, feature-map-v1.md. 브랜치 `feat/stage3` (feat/stage2 9352489에서 분기, PR #2 머지 전이라), draft PR base=feat/stage2.

## 진행 규칙
- 한 번 실행에 체크 안 된 첫 단계 하나: 설계 메모(docs/design/stage3-s3-N-*-v1.md) → 코드 → pytest(메모리+Postgres) → pnpm build → 체크 + 결과 한 줄 → 커밋·푸시.
- 질문하지 않음. 갈리는 선택은 기본값 + "결정 기록"에 이유.
- 사용자만 줄 수 있는 값은 가짜 구현 + .env.example.
- 18:00 이후 시작한 실행은 진행 중인 단계만 커밋·푸시하고 끝.

## 단계
- [x] S3-1 F12 페이지 생성 BE+FE: pages 테이블(Alembic 0006), page_create 도구(LLM이 제목+HTML 생성), 저장 시 위험 태그 정리, GET /api/pages, /p/[id] 화면(sandbox iframe), 채팅에 page 블록 카드, 테스트
  - 결과(2026-12-18 15:37 실행): pytest 117 통과(메모리+Postgres, 페이지 테스트 5), Alembic 0006 up/down 확인, pnpm build 통과(/p, /p/[id], mock-api/pages). 메모 design/stage3-s3-1-pages-v1.md
- [x] S3-2 F11 Home 패널 BE+FE: panels 테이블(0007), 패널 생성/삭제/갱신 주기, 2단계 스케줄러 재사용해 주기마다 에이전트로 값 갱신, panel_create 도구, /home 화면(카드 그리드), 테스트
  - 결과(2026-12-21 09:45 실행): pytest 129 통과(메모리+Postgres, 패널 테스트 12), Alembic 0007 up/down 확인, pnpm build 통과(/home, mock-api/panels), gen-types. 메모 design/stage3-s3-2-panels-v1.md
- [x] S3-3 F10 브라우저 에이전트: 설계 문서 + 최소 골격(BrowserDriver 인터페이스, FakeBrowserDriver, browser_task 도구, 진행 스크린샷 SSE 이벤트 자리, 결제 단계는 F6 승인으로), 실제 Playwright는 선택 설치로 문서화, 테스트
  - 결과(2026-12-21 10:30 실행): pytest 138 통과(메모리+Postgres, 브라우저 테스트 9), pnpm build 통과, DB 변경 없음. 메모 design/stage3-s3-3-browser-v1.md
- [x] S3-4 마무리: F6 승인 24시간 만료 보완(명세 항목), README·gen-types·docs/design/stage3-complete-v1.md, CHANGELOG
  - 결과(2026-12-21 10:50 실행): pytest 142 통과(메모리+Postgres), pnpm build 통과, DB 스키마 변경 없음(status 문자열에 expired 추가). 메모 design/stage3-complete-v1.md
- [x] S3-5 페이지 공개/비공개 공유 토글(F12 후속): pages.is_public(Alembic 0008), PATCH /api/pages/{id}, 비공개면 /html 404, 페이지 화면에 토글
  - 결과(2026-12-21 11:30 실행): pytest 142 통과(메모리+Postgres), Alembic 0008 up/down 확인, pnpm build 통과. 메모 design/stage3-s3-5-page-share-v1.md

## 결정 기록
- S3-1: 페이지 카드(PageBlock)는 LLM이 respond로 쓰지 않고, page_create 성공 시 서버가 답변 끝에 붙임(지어낸 page_id 방지). 범용 장치: ToolOutput.blocks → 루프가 최종 블록 뒤에 방출.
- S3-1: HTML 정리는 표준 라이브러리 HTMLParser 기반 차단 목록(script·iframe·form·on* 등). 화면은 iframe sandbox=""(스크립트 불가) + /html 응답 CSP sandbox로 두 겹 방어. 페이지 안 JS(지도·차트)는 지원 안 함.
- S3-1: 공유 링크는 단일 사용자 앱이라 인증 없이 /api/pages/{id}/html (UUID 추측 불가). 공개/비공개 전환은 이후 과제.
- 샌드박스: /tmp가 초기화돼 micromamba(linux-aarch64)로 Postgres 17 + pgvector를 /tmp/pgenv에 다시 설치.

- S3-2: 패널은 새 테이블 + 2단계 Scheduler에 작업 추가(extra). 주기 15~1440분(기본 60, null=끔), 결과는 대화에 안 남기고 카드만 덮어씀, 실패 시 이전 값 유지, 승인 필요 도구는 패널에서 실행 안 함, 갱신 안에서 panel_create·schedule_create 금지. FE는 polling(20초, pending이면 5초).
- 샌드박스(2026-12-21): /tmp 초기화 → micromamba linux-aarch64로 /tmp/pgenv 재설치, initdb /tmp/pgdata.

- S3-3: 결제는 browser_pay 도구 분리 + F6 승인 재사용. 진행 이벤트는 도구 종료 후 일괄(실시간 스트리밍·스크린샷 표시·로그인 보안 폼은 이후 과제). 실제 Playwright는 선택 설치+자리만.

- S3-4: 만료는 별도 스케줄러 없이 읽을 때(get/list/decide) 게으르게 처리. TTL은 APPROVAL_TTL_HOURS(기본 24). 만료 카드는 새로고침해도 '만료됨'으로 남음, 승인 시도는 409 APPROVAL_EXPIRED.

- S3-5: 기본 비공개(기존 페이지도 0008 후 비공개), 비공개 /html은 404(존재 숨김), 앱 내 보기는 공개 여부와 무관.

## 재개 기록 (2026-12-21 09:44 KST)
- 사용자 "오늘 다시 마저 진행. 4시간 동안 혼자 계속 작업해" → 13:50 KST까지 오토파일럿 재개. 이후 시간이 남으면 S3-5 페이지 공개/비공개 공유 토글 추가.

## 멈춤 기록 (2026-12-18 16:10 KST)
- 사용자 요청("16:15쯤 거기까지만 기록하고 멈춰도 돼")으로 오토파일럿 종료. 예약 작업 취소.
- 완료: S3-1 (커밋 9fb93c3, pytest 117, pnpm build 통과). 미커밋 변경 없음.
- 다음에 이어갈 곳: S3-2 F11 Home 패널 → S3-3 F10 브라우저 골격 → S3-4 마무리.
- PR: #2(feat/stage2→main), #3(feat/stage3→feat/stage2) 모두 draft. #2 머지 후 #3 base를 main으로 변경.
- PC 할 일: `uv run alembic upgrade head`(0002~0006), .env 실제 키로 동작 확인.
