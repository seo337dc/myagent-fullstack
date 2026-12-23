# 변경 기록

## 2026-12-23
- Windows 로컬 실행 수정: tzdata(Windows 전용) 추가로 Asia/Seoul 시간대 오류 해결, 프로젝트 updated_at 단조 증가 시각(clock.py)으로 정렬 테스트 안정화, .claude/launch.json. pytest 151 (design/windows-local-fix-v1.md)
- QA 체크리스트 v2: Gemini 실제 모델 테스트 순서(한도 고려 우선순위 1~4) (qa/manual-test-checklist-v2.md)
- .env.example: 기본 LLM_PROVIDER=gemini(키 없으면 가짜로 폴백), OPENAI_BASE_URL·MEMORY_AUTO_EXTRACT·GEMINI_EMBEDDING_MODEL 추가, 키 넣지 말라는 경고
- Gemini 실제 키 검증 후 수정: 도구 스키마 평탄화(flatten_schema, 중첩 $defs 400 해결), Gemini 3 thought_signature 왕복(ToolCall.extra), 기본 모델 gemini-3.5-flash-lite(3.8-flash 무료 하루 20회). 실제 대화·기억 저장·검색 확인 (design/llm-providers-gemini-ollama-v2.md)

## 2026-12-22
- 무료 AI 모델 연결: LLM_PROVIDER=gemini(Google AI Studio 무료 티어, 카드 불필요)·ollama(로컬). OpenAIClient에 base_url, tool_choice required→auto 폴백. EMBEDDING_PROVIDER(auto/openai/gemini/ollama/fake), 임베딩 1536차원 맞춤(fit_dim) → DB 변경 없음. pytest 149 (design/llm-providers-gemini-ollama-v1.md)

## 2026-12-21 (3단계 재개)
- S3-5 페이지 공개/비공개 토글: Alembic 0008 pages.is_public(기본 비공개), PATCH /api/pages/{id}, 비공개 /html 404, /p/[id] 토글·링크 복사. pytest 142, pnpm build 통과 (design/stage3-s3-5-page-share-v1.md)
- S3-4 마무리: F6 승인 24시간 만료(expired, APPROVAL_EXPIRED 409, 게으른 처리), README, gen-types, design/stage3-complete-v1.md. pytest 140+, pnpm build 통과
- S3-3 F10 브라우저 에이전트 골격: BrowserDriver/Fake/Playwright 자리, browser_task·browser_pay(F6 승인), SSE browser_progress, pytest 138
- S3-2 F11 Home 패널 BE+FE (Alembic 0007 panels, PanelService, Scheduler extra 작업으로 주기 갱신, /api/panels CRUD+refresh, panel_create 도구, /home 카드 그리드, mock-api/panels). pytest 129개, pnpm build 통과 (design/stage3-s3-2-panels-v1.md)

## 2026-12-18 (3단계)
- S3-1 F12 페이지 생성 BE+FE (Alembic 0006 pages, HTML 정리, page_create 도구 → page 카드, /api/pages, /p·/p/[id] sandbox iframe, mock-api/pages). pytest 117개, pnpm build 통과 (plan/stage3-autopilot-v1.md, design/stage3-s3-1-pages-v1.md)

## 2026-12-18 (2단계)
- S2-7 F9 스킬 BE+FE (Alembic 0005 skills, SkillService, /api/skills CRUD, 질문 유사도 자동 주입, skill_save 도구, /skills 화면, mock-api/skills). pytest 108개, pnpm build 통과 (docs/design/stage2-s2-7-skills-v1.md). test_tasks 가짜 시계 시간 의존 수정
- apps/api: S2-5 F8 예약 작업 BE (Alembic 0004 scheduled_tasks·task_runs, TaskService, asyncio Scheduler, /api/tasks CRUD+run+runs, schedule_create 도구, 가짜 LLM 예약 시나리오). pytest 100개 (docs/design/stage2-s2-5-tasks-be-v1.md)
- S2-4 F6 승인 카드 FE: ApprovalCard, useChatStream.decide, approval_request 이벤트, mock-api/approvals (docs/design/stage2-s2-4-approval-fe-v1.md)
- plan/stage2-autopilot-v1: 2단계 오토파일럿 계획 S2-1~S2-8
- design/stage2-s2-1-projects-v1: F2 프로젝트 BE 설계 (projects 테이블, API 9개, 지침 주입, 보관·삭제 규칙)
- apps/api: S2-1 F2 프로젝트 BE (Alembic 0002 projects, ProjectRepository InMemory/Postgres, ProjectService, /api/projects CRUD + messages + stream, chat API에 project_id, 프로젝트 지침 시스템 프롬프트 주입, InMemory 메시지 저장소 대화별 분리). pytest 69개(메모리 38 + Postgres 31)
- design/stage2-s2-2-projects-fe-v1: F2 프로젝트 FE 메모
- apps/web: S2-2 F2 프로젝트 FE (사이드바 목록·생성, /projects/[id] ChatView 재사용, 설정 패널 이름·지침·보관·삭제, useProjects, mock-api/projects, api.gen.ts 재생성). pnpm build 통과

## 2026-12-10
- prompts/dev-prompt-v1: Next.js 단일 구조 (폐기)
- prompts/dev-prompt-v2: Next.js + FastAPI 분리, MVP 축소 — 현재 기준
- design/step1-structure-v1: 모노레포 폴더 구조와 모듈 설명
- product/feature-map-v1: Hark 클론 기능 정의서(F1~F12), MVP = 단일 스레드+자동 메모리+도구 호출+리치 블록
- product/feature-spec-v1: 다이어그램 포함 기능 명세서 (Page로도 제작)
- product/functional-spec-v1: 표 형식 기능 명세 (MVP 세부 ID, 예외, 우선순위, 화면 목록)
- design/flowcharts-v1: FC1 메시지 처리, FC2 기억 추출, FC3 승인, FC4 화면 이동
- design/wireframes-v1: S1 메인 채팅, S2 기억, S3 승인 카드, S4 설정, S5 예약 작업
- design/step1-structure-v2: 단일 스레드, 블록 렌더러, SSE 이벤트 6종, services/repositories 레이어, OpenAPI 타입 생성, 2단계 자리 표시
- design/step2-db-schema-v1: ERD, 5개 테이블(users, conversations, messages, tool_calls, memories), 인덱스·제약, 주요 쿼리, 2단계 테이블 자리
- Page v1.2: DB 스키마(ERD) 섹션 추가
- design/step2-db-schema-v1.dbml: dbdiagram.io용 DBML (MVP 5개 테이블)
- design/step3-api-spec-v1: API 명세 (A1~A7, SSE 6종 상세, 오류 코드, 블록 스키마, 2단계 자리)
- Page v1.3: API 명세 섹션 추가 (엔드포인트, 시퀀스 SVG, SSE, 오류)
- apps/web: Step 4-1 S1 채팅 UI 코드 (Next.js 15, mock-api로 A2·A3·A4 흉내, next build 통과)
- apps/api: Step 4-2 FastAPI 뼈대 (A1~A4, 메모리 저장소 + 가짜 LLM, 에이전트 루프 최대 10회, respond 블록 검증, 멈춤·연결 끊김 처리, pytest 10개 통과) + 루트 Makefile
- apps/api: Step 4-3 Postgres 연결 (SQLAlchemy 2.0 async, Alembic 0001, PostgresMessageRepository, /health DB 체크, 연결 끊김 저장 shield) + docker-compose(pgvector) + Makefile db/migrate/test-db
- design/step2-db-schema-v2.dbml: tool_calls에 call_id·seq·summary, 메시지 인덱스에 id 추가
- apps/api: Step 4-4 실제 LLM 어댑터 (OpenAI·Anthropic, LLM_PROVIDER, 키 없으면 가짜), 시스템 프롬프트, pytest 30개 통과
- design/step4-backend-v1: 4-2~4-4 구현 기록 (구조도, 결정과 이유, 테스트)
- apps/api: Step 4-5 F3 자동 기억 (임베딩 OpenAI/가짜, MemoryRepository 메모리·Postgres(pgvector), 답변 뒤 추출 Rule/LLM, memory_write·memory_search 실제, 대화 프롬프트 주입, A5~A7)
- apps/web: Step 4-6 S2 /memory 화면 (필터 칩·의미 검색·편집·삭제 모달, useMemories 훅, mock-api A5~A7, 사이드바 링크)
- apps/api: Step 4-7 web_search(Tavily/가짜)·web_fetch(SSRF 차단) + links 블록 URL 검증, pytest 53개 / apps/web: types/api.gen.ts 생성, next build 통과
- design/step4-mvp-complete-v1: 4-5~4-7 기록 (기억 흐름, S2 화면, 웹 도구, 결정과 이유)
- apps/api: S2-3 F6 승인 카드 BE (approvals 테이블 Alembic 0003, requires_approval 도구, SSE approval_request, GET/POST /api/approvals, send_email 가짜 발송, pytest 79개) / design/stage2-s2-3-approval-be-v1
- apps/web: S2-6 F8 예약 작업 FE (/tasks 목록·생성 폼·일시정지/재개·지금 실행·삭제·최근 실행, useTasks 훅, mock-api tasks, 사이드바 링크, pnpm build 통과) / design/stage2-s2-6-tasks-fe-v1
- apps/api: S2-8 F1-05 긴 대화 요약 (agent/summary.py, HISTORY_CHAR_BUDGET) / design/stage2-complete-v1 (2단계 정리, F7 계정 연동 설계) / README 갱신
- docs: 3단계 오토파일럿 멈춤 기록 (S3-1까지 완료, 다음 S3-2)
- docs: qa/manual-test-checklist-v1 (MVP~3단계 수동 테스트 체크리스트)
