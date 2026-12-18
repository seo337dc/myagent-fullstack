# 2단계 오토파일럿 계획 (V1)

2026-12-18 10:12 사용자 요청: "질문하지 말고 기능 명세서 기준으로 8시간 동안 계속 작업".
기준 문서: docs/product/feature-spec-v1.md, functional-spec-v1.md, feature-map-v1.md, docs/design/*.
브랜치: `feat/stage2` (한 브랜치에 단계별 커밋, draft PR 하나). main에 직접 푸시하지 않음, 머지는 사용자가.

## 진행 규칙
- 한 번 실행에 아래 체크 안 된 첫 단계 하나를 끝까지: 설계 메모 → 코드 → 테스트(pytest) → `pnpm build` → 커밋·푸시.
- 끝나면 이 파일의 체크박스를 [x]로 바꾸고 한 줄 결과(커밋 해시, 테스트 수)를 적는다.
- 사용자에게 질문하지 않는다. 갈리는 선택은 기본값을 고르고 "결정" 줄에 이유를 남긴다.
- 사용자만 줄 수 있는 값(API 키, OAuth 클라이언트 시크릿)이 필요하면 가짜 구현 + .env.example 항목만 두고 넘어간다.

## 단계
- [x] S2-1 F2 프로젝트 BE: projects 테이블(Alembic 0002), 프로젝트별 대화 스레드, 프로젝트 CRUD API, 채팅 API에 project_id(없으면 메인 대화), 프로젝트별 지침(instructions)을 시스템 프롬프트에 주입, 테스트
  - 결과(2026-12-18 10:20 실행, 8837274): pytest 69 passed(메모리 38 + Postgres 31), pnpm build 통과. 설계 design/stage2-s2-1-projects-v1.md
- [x] S2-2 F2 프로젝트 FE: 사이드바 프로젝트 목록·생성, /projects/[id] 채팅 화면(기존 ChatView 재사용), mock-api, 타입 생성
  - 결과(2026-12-18 10:20 실행): pnpm build 통과(/projects/[id], mock-api/projects 추가), mock-api curl 확인, pytest 69 그대로. 메모 design/stage2-s2-2-projects-fe-v1.md
- [x] S2-3 F6 승인 카드 BE: 도구에 requires_approval, approvals 테이블, SSE 이벤트 approval_request, POST /api/approvals/{id} (approve/reject) 후 루프 재개, 예시 도구 send_email(가짜 발송), 테스트
  - 결과(2026-12-18 10:55 실행): pytest 79 통과(메모리+Postgres, 승인 테스트 5×2), Alembic 0003 up/down 확인. 메모 design/stage2-s2-3-approval-be-v1.md
- [x] S2-4 F6 승인 카드 FE: ApprovalCard(승인/거절, 처리 후 상태 표시), useChatStream에 이벤트 추가, mock 시나리오
  - 결과(2026-12-18 11:20 실행): pnpm build 통과, mock-api curl로 approval_request → 승인 SSE → 재승인 409 확인. BE 변경 없음(pytest 79 유지). 메모 design/stage2-s2-4-approval-fe-v1.md
- [x] S2-5 F8 예약 작업 BE: scheduled_tasks·task_runs 테이블, asyncio 스케줄러(once/interval/daily), CRUD API, schedule_create 도구, 실행 결과를 대상 스레드에 메시지로 저장, 테스트(시간 주입)
  - 결과(2026-12-18 12:21 실행): pytest 100 통과(메모리 50 + Postgres 50), Alembic 0004 upgrade/downgrade 확인. 메모 design/stage2-s2-5-tasks-be-v1.md
- [x] S2-6 F8 예약 작업 FE: /tasks 화면(목록·일시정지·삭제·최근 실행), mock-api
  - 결과(2026-12-18 13:25 실행): pnpm build 통과(/tasks 포함), mock-api curl로 생성·검증오류·일시정지·지금 실행·기록·삭제 확인. BE 변경 없음(pytest 100 유지, 이번 실행은 Postgres 미기동). 메모 design/stage2-s2-6-tasks-fe-v1.md
- [x] S2-7 F9 스킬 BE+FE: skills 테이블, CRUD API, 질문과 임베딩 유사도로 관련 스킬 자동 로드(프롬프트 주입), skill_save 도구, /skills 화면
  - 결과(2026-12-18 14:21 실행): pytest 108 통과(메모리 54 + Postgres 54), Alembic 0005 up/down 확인, pnpm build 통과(/skills, mock-api/skills). 메모 design/stage2-s2-7-skills-v1.md
- [x] S2-8 마무리: F1-05 긴 대화 요약(토큰 예산 초과 시 오래된 메시지 요약), F7 계정 연동은 설계 문서만(OAuth 키 필요), README·gen-types·docs/design/stage2-complete-v1.md, CHANGELOG
  - 결과: pytest 112 통과(메모리+Postgres), FE 변경 없음. 규칙 기반 요약 + F7 설계 문서 + README

## 결정 기록
- S2-1: 동시 답변은 앱 전체 1개 유지(단일 사용자, 단순함 우선).
- S2-1: 보관(archive)된 프로젝트는 읽기 전용 → 새 질문 409 PROJECT_ARCHIVED. 삭제는 하드 삭제, 기억은 공통이라 유지.
- S2-1: 대화 API는 두 길 모두 지원: /api/projects/{id}/messages·stream(REST 경로) + /api/chat/*의 project_id(기존 훅 재사용용).
- S2-1: InMemory 메시지 저장소가 conversation_id를 무시하던 것을 대화별 분리로 수정.
- 샌드박스: apt 권한이 없어 Postgres 17 + pgvector를 micromamba(conda-forge)로 /tmp/pgenv에 설치해 Postgres 테스트까지 실행.
- S2-2: FE는 /chat/*?project_id 경로를 사용(기존 훅에 인자 하나), 프로젝트 전환은 key={id} remount.
- S2-2: types/api.gen.ts는 app.openapi()를 파일로 뽑아 생성(서버 띄울 필요 없음).
- S2-3: 멈춘 스트림은 정상 종료(done), 재개는 새 스트림·새 메시지. 대화 상태는 approvals.context(JSONB). ApprovalBlock은 저장용 블록에만(LLM 스펙 제외).
- S2-4: 카드 상태 = 서버 status + 세션 decisions override, 진행 중 답변이 있으면 버튼 잠금.
- S2-5: 밀린 실행은 1회만, 예약 실행 중 승인 필요 도구는 실행 안 하고 안내만, 예약 안에서 재예약 금지, 스케줄러는 단일 프로세스(tick 20초).
- S2-6: 시각 입력은 서울 시간 고정, 실행 기록은 펼칠 때만 요청, 목록은 15초 polling.
- S2-7: 스킬 임베딩은 이름+설명, 유사도 0.3·상위 2개 주입. test_tasks 가짜 시계는 실제 현재 시각 기준으로 변경(시간 의존 실패 수정). 샌드박스 /tmp가 초기화돼 Postgres를 다시 설치함.
- S2-8: 요약은 규칙 기반(앞 80자 발췌, 예산 12,000자, 최소 최근 4개). LLM 요약은 이후 과제. F7은 OAuth 키가 필요해 설계 문서만.
