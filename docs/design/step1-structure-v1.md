# Step 1. 모노레포 폴더 구조 v1 (2026-12-10)
기준 프롬프트: dev-prompt-v2

## 폴더 구조
```
personal-agent/
├─ apps/
│  ├─ web/                      # Next.js (App Router, TS, Tailwind)
│  │  ├─ app/
│  │  │  ├─ layout.tsx
│  │  │  ├─ page.tsx            # → /chat 리다이렉트
│  │  │  ├─ chat/[id]/page.tsx  # 채팅 화면
│  │  │  └─ memory/page.tsx     # 기억 보기/삭제
│  │  ├─ components/
│  │  │  ├─ chat/               # MessageList, Composer, ToolCallCard
│  │  │  └─ sidebar/            # ConversationList
│  │  ├─ lib/
│  │  │  ├─ api.ts              # fetch 래퍼 (NEXT_PUBLIC_API_URL)
│  │  │  └─ sse.ts              # SSE 파서 → 이벤트 콜백
│  │  └─ types/events.ts        # token | tool_start | tool_result | done | error
│  └─ api/                      # FastAPI (uv)
│     ├─ pyproject.toml
│     ├─ alembic/               # DB 마이그레이션
│     └─ app/
│        ├─ main.py             # FastAPI 앱, CORS, 라우터 등록
│        ├─ config.py           # pydantic-settings로 .env 로드
│        ├─ db/
│        │  ├─ session.py       # async engine, get_session 의존성
│        │  └─ models.py        # SQLAlchemy 모델
│        ├─ schemas/            # Pydantic 요청/응답 모델
│        ├─ routers/
│        │  ├─ conversations.py # 대화 CRUD
│        │  ├─ chat.py          # POST /chat/{id}/stream (SSE)
│        │  └─ memories.py      # 기억 목록/삭제
│        ├─ llm/
│        │  ├─ base.py          # LLMClient 인터페이스 (chat, stream, tools)
│        │  ├─ openai_client.py
│        │  └─ anthropic_client.py
│        ├─ agent/
│        │  ├─ loop.py          # 에이전트 루프 (최대 10회)
│        │  ├─ context.py       # 시스템 프롬프트 + 기억 + 이력 조립
│        │  └─ prompts/system.md
│        ├─ tools/
│        │  ├─ registry.py      # @tool 데코레이터, JSON 스키마 생성
│        │  ├─ time.py          # get_current_time
│        │  ├─ search.py        # web_search
│        │  └─ memory.py        # memory_write / memory_search
│        └─ memory/
│           └─ embeddings.py    # 임베딩 생성, pgvector 검색
├─ docker-compose.yml           # postgres (pgvector/pgvector 이미지)
├─ .env.example                 # LLM_PROVIDER, *_API_KEY, DATABASE_URL, TAVILY_API_KEY
└─ README.md
```

## 모듈 역할 (BE 개념 한 줄씩)
- routers: Express의 라우트 파일과 같음. HTTP 입출력만 담당하고 로직은 agent/tools에 위임.
- schemas vs db/models: Pydantic은 API 입출력 검증(프론트의 zod 역할), SQLAlchemy 모델은 DB 테이블 매핑.
- 의존성 주입(Depends): 요청마다 DB 세션을 만들어 라우터에 넣어주는 FastAPI 기능. React Context와 비슷한 감각.
- llm/base.py: 프로바이더 교체를 위한 어댑터. 에이전트 코드는 이 인터페이스만 앎.
- agent/loop.py: async generator로 이벤트를 yield → chat 라우터가 SSE로 흘려보냄.
- tools/registry.py: 함수 + Pydantic 모델 → LLM에 줄 tool 스펙 자동 변환. requires_approval는 지금은 플래그만.

## 데이터 흐름
Composer 입력 → POST /chat/{id}/stream → context 조립 → LLM 스트림 → (tool call → registry 실행 → 결과 재투입)* → SSE 이벤트 → web에서 MessageList/ToolCallCard 렌더 → 완료 시 messages, tool_calls 저장

## 실행 방법 (뼈대 생성 후)
```
docker compose up -d                       # postgres
cd apps/api && uv sync && uv run alembic upgrade head
uv run fastapi dev app/main.py             # http://localhost:8000/docs
cd apps/web && pnpm i && pnpm dev           # http://localhost:3000
```

## 테스트
- GET http://localhost:8000/health → {"status":"ok"}
- /docs(Swagger)에서 대화 생성 API 호출해보기

## 다음 단계
Step 2: DB 스키마 (conversations, messages, memories, tool_calls)
