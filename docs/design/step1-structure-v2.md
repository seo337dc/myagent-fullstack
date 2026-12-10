# Step 1. 모노레포 폴더 구조 v2 (2026-12-10)
기준: functional-spec-v1, flowcharts-v1, wireframes-v1. v1 대비 Hark 클론 모델 반영.

## v1 → v2 무엇이 바뀌었나
| # | v1 | v2 | 이유 |
|---|---|---|---|
| 1 | 대화 목록 + /chat/[id] | 메인 대화 하나(/) + 사이드바(대화·기억, 2단계에 프로젝트·예약) | F1 단일 스레드 |
| 2 | 답변 = 문자열 | 답변 = 블록 배열, 프론트에 블록별 렌더러 | F5 리치 블록 |
| 3 | SSE: token/tool/done | SSE: text_delta / block / tool_start / tool_result / done / error | 블록 단위 표시 + 진행 카드 |
| 4 | 메모리 = 도구만 | 도구 + 답변 후 자동 추출(백그라운드) | F3-01 자동 메모리, FC2 |
| 5 | 로직이 router/agent에 섞일 수 있음 | services 레이어 분리 (router → service → repository) | 테스트·확장 쉬움 |
| 6 | 타입 수동 관리 | FastAPI OpenAPI → 프론트 TS 타입 자동 생성 | FE/BE 타입 불일치 방지 |
| 7 | 2단계 고려 없음 | 2단계 폴더 자리만 표시(*) | 나중에 구조 안 갈아엎게 |

## 폴더 구조 (* = 2단계, 지금은 만들지 않음)
```
personal-agent/
├─ apps/
│  ├─ web/                          # Next.js (App Router, TS, Tailwind)
│  │  ├─ app/
│  │  │  ├─ layout.tsx              # 사이드바 + 본문 레이아웃
│  │  │  ├─ page.tsx                # S1 메인 채팅
│  │  │  ├─ memory/page.tsx         # S2 기억 관리
│  │  │  ├─ settings/page.tsx *     # S4 연동
│  │  │  ├─ tasks/page.tsx *        # S5 예약 작업
│  │  │  └─ projects/[id]/page.tsx *# F2 프로젝트
│  │  ├─ components/
│  │  │  ├─ layout/Sidebar.tsx
│  │  │  ├─ chat/
│  │  │  │  ├─ ChatView.tsx         # 메시지 목록 + 무한 스크롤(F1-04)
│  │  │  │  ├─ MessageBubble.tsx
│  │  │  │  ├─ ToolProgressCard.tsx # F4-03 진행 카드
│  │  │  │  ├─ Composer.tsx         # 입력 + 전송/중단(F1-06)
│  │  │  │  └─ ApprovalCard.tsx *   # S3 승인 카드
│  │  │  ├─ blocks/                 # F5 블록 렌더러
│  │  │  │  ├─ BlockRenderer.tsx    # type → 컴포넌트 매핑
│  │  │  │  ├─ TextBlock.tsx
│  │  │  │  ├─ TableBlock.tsx
│  │  │  │  ├─ SummaryBlock.tsx
│  │  │  │  ├─ LinksBlock.tsx
│  │  │  │  └─ UnknownBlock.tsx     # F5-06 fallback
│  │  │  └─ memory/
│  │  │     ├─ MemoryList.tsx
│  │  │     ├─ MemoryCard.tsx       # 편집/삭제
│  │  │     └─ MemoryFilters.tsx    # 카테고리 칩
│  │  ├─ hooks/
│  │  │  ├─ useChatStream.ts        # SSE 연결·이벤트 → 상태
│  │  │  └─ useMemories.ts
│  │  ├─ lib/
│  │  │  ├─ api.ts                  # fetch 래퍼
│  │  │  └─ sse.ts                  # SSE 파서
│  │  └─ types/
│  │     ├─ api.gen.ts              # OpenAPI에서 자동 생성 (수정 금지)
│  │     └─ events.ts               # SSE 이벤트 유니온 타입
│  └─ api/                          # FastAPI (uv)
│     ├─ pyproject.toml
│     ├─ alembic/
│     ├─ tests/                     # pytest
│     └─ app/
│        ├─ main.py                 # 앱 생성, CORS, 라우터 등록
│        ├─ config.py               # .env 설정
│        ├─ db/
│        │  ├─ session.py
│        │  └─ models.py            # conversations(type: main|project), messages, memories, tool_calls
│        ├─ schemas/
│        │  ├─ blocks.py            # TextBlock, TableBlock, SummaryBlock, LinksBlock (Pydantic)
│        │  ├─ events.py            # SSE 이벤트 모델
│        │  ├─ messages.py
│        │  └─ memories.py
│        ├─ routers/                # HTTP 입출력만
│        │  ├─ chat.py              # GET /chat/messages, POST /chat/stream, POST /chat/stop
│        │  ├─ memories.py          # GET/PATCH/DELETE /memories
│        │  └─ health.py
│        ├─ services/               # 비즈니스 로직
│        │  ├─ chat_service.py      # 메인 대화 확보, 메시지 저장, 에이전트 실행 연결
│        │  ├─ memory_service.py    # 검색·저장·수정·삭제
│        │  └─ compaction.py        # F1-05 긴 대화 요약
│        ├─ repositories/           # DB 접근만 (SQL 쿼리)
│        │  ├─ message_repo.py
│        │  └─ memory_repo.py
│        ├─ agent/
│        │  ├─ loop.py              # FC1 루프 (최대 10회, 오류 처리)
│        │  ├─ context.py           # 규칙 + 기억 + 최근 대화 + 도구 목록 조립
│        │  ├─ respond.py           # 최종 답변용 respond(blocks) 도구 + 검증
│        │  ├─ memory_extractor.py  # FC2 답변 후 기억 추출
│        │  └─ prompts/system.md
│        ├─ llm/
│        │  ├─ base.py
│        │  ├─ openai_client.py
│        │  └─ anthropic_client.py
│        ├─ tools/
│        │  ├─ registry.py          # @tool, requires_approval 플래그
│        │  ├─ time.py
│        │  ├─ web.py               # web_search, web_fetch
│        │  └─ memory.py            # memory_write, memory_search
│        ├─ memory/embeddings.py
│        └─ jobs/ *                 # F8 예약 작업 워커
├─ docker-compose.yml               # postgres + pgvector
├─ .env.example
├─ Makefile                         # dev, migrate, gen-types, test
└─ README.md
```

## 레이어 흐름 (프론트로 치면)
router(=page에서 이벤트 받기) → service(=custom hook의 로직) → repository(=API 호출 함수) → DB

## 답변 블록 형식
LLM은 마지막에 respond 도구로 답한다:
```json
{"blocks":[
  {"type":"text","text":"토요일은 맑고 일요일은 흐려요."},
  {"type":"table","title":"주말 날씨","columns":["요일","날씨","기온"],"rows":[["토","맑음","18°"],["일","흐림","16°"]]}
]}
```
서버는 Pydantic으로 검증 → text는 text_delta로 흘려보내고, 나머지는 block 이벤트로 통째 전송.

## SSE 이벤트
| event | data | 화면 |
|---|---|---|
| tool_start | {id, name, input_summary} | 진행 카드 "웹 검색 중…" |
| tool_result | {id, status, summary} | 진행 카드 "완료 (5건)" / 실패 |
| text_delta | {text} | 말풍선에 글자 추가 |
| block | {block} | 표/요약/링크 카드 추가 |
| done | {message_id} | 입력창 활성 |
| error | {code, message} | 다시 시도 버튼 |

## 실행 방법
```
make db         # docker compose up -d
make migrate    # alembic upgrade head
make api        # uv run fastapi dev app/main.py  → :8000/docs
make gen-types  # openapi-typescript → apps/web/types/api.gen.ts
make web        # pnpm dev → :3000
make test       # pytest
```

## 다음
Step 2: DB 스키마 (conversations, messages, memories, tool_calls) + ERD
