# MyAgent API (FastAPI) — MVP (Step 4-7)

A1~A4 + 에이전트 루프. 저장소는 `DATABASE_URL`이 있으면 Postgres, 없으면 메모리.
LLM은 `LLM_PROVIDER`(openai|anthropic) + 키가 있으면 실제, 없으면 가짜.
기억(A5~A7)은 OPENAI_API_KEY가 있으면 실제 임베딩, 웹 검색은 TAVILY_API_KEY가 있으면 실제.

## 실행 (루트에서)
```bash
cp apps/api/.env.example apps/api/.env   # 키·DB 주소 채우기
make db          # docker: Postgres 16 + pgvector
make migrate     # alembic upgrade head (개발·테스트 DB)
make api         # http://localhost:8000/docs
make test-db     # pytest 53개 (메모리 + Postgres)
```
DB 없이 빠르게: `.env`에서 DATABASE_URL을 지우고 `make api`, `make test`.

프론트를 이 서버에 붙이기: `apps/web/.env.local`에
```
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```
넣고 `pnpm dev` 다시 시작.

## 구조 (router → service → repository)
```
app/
  main.py            앱 생성, CORS(expose X-Message-Id), 오류 형식, 라우터 등록
  config.py          .env 설정
  errors.py          {error:{code,message}} 통일
  deps.py            의존성 주입 (구현 교체 지점)
  routers/           health.py(A1), chat.py(A2·A3·A4) — HTTP 입출력만
  services/          chat_service.py(검증·저장·스트림), stream_registry.py(멈춤 신호)
  repositories/      message_repo.py — Protocol + InMemory 구현
  agent/             loop.py(최대 10회 루프), respond.py(최종 답변 도구·블록 검증)
  llm/               base.py(인터페이스), fake.py(키워드 시나리오)
  tools/             registry.py(@tool 등록), builtin.py(시간·검색·기억 — 일부 가짜)
  schemas/           blocks.py, messages.py, events.py — 프론트 types/와 1:1
  db/                models.py(테이블 5개), session.py
  llm/               + openai_client.py, anthropic_client.py, factory.py
  agent/             + context.py, prompts/system.md
alembic/versions/    0001_init_mvp_tables.py
  memory/            embedder.py, extractor.py
  web/               search.py(Tavily), fetch.py(SSRF 차단)
  services/          + memory_service.py
  routers/           + memories.py (A5~A7)
tests/               pytest 53개
```

## 테스트 문장 (가짜 LLM)
| 입력에 포함 | 결과 |
|---|---|
| 날씨 | web_search → 텍스트 + 표 |
| 요약 | 텍스트 + 요약 카드 |
| 기억 | memory_search → 텍스트 |
| 시간 / 몇 시 | get_current_time → 텍스트 |
| 실패 | 검색 실패 카드 → 사과 텍스트 |
| 에러 | error 이벤트 (다시 시도) |
| 반복 | 도구 10번 → MAX_ITERATIONS 오류 |
| 그 외 | 따라 말하기 |
