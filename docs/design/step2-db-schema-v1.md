# Step 2. DB 스키마 v1 (2026-12-10)
기준: step1-structure-v2, functional-spec-v1. DB: PostgreSQL 16 + pgvector. (* = 2단계, 지금은 만들지 않음)

## ERD
```mermaid
erDiagram
  users ||--o{ conversations : has
  users ||--o{ memories : has
  conversations ||--o{ messages : contains
  messages ||--o{ tool_calls : triggers
  messages ||--o{ memories : "source of"
  users {
    uuid id PK
    text name
    text timezone
    timestamptz created_at
  }
  conversations {
    uuid id PK
    uuid user_id FK
    text type "main | project"
    text title
    text summary "F1-05 압축 요약"
    uuid summary_until_message_id
    timestamptz created_at
    timestamptz updated_at
  }
  messages {
    uuid id PK
    uuid conversation_id FK
    text role "user | assistant"
    jsonb blocks "F5 블록 배열"
    text plain_text "LLM·검색용 평문"
    text status "streaming | complete | stopped | error"
    int token_count
    timestamptz created_at
  }
  tool_calls {
    uuid id PK
    uuid message_id FK
    text name
    jsonb input
    jsonb output
    text status "running | success | error"
    text error
    int duration_ms
    timestamptz started_at
    timestamptz finished_at
  }
  memories {
    uuid id PK
    uuid user_id FK
    text category "profile | preference | person | ongoing"
    text content
    vector embedding "1536"
    text source "auto | tool | manual"
    uuid source_message_id FK
    timestamptz created_at
    timestamptz updated_at
  }
```

## 테이블 설명
| 테이블 | 한 줄 설명 | 관련 기능 | 프론트로 치면 |
|---|---|---|---|
| users | 사용자 (MVP는 1명 고정 seed) | - | 로그인 유저 객체 |
| conversations | 대화 묶음. MVP는 type=main 1개 | F1, F2* | 채팅방 |
| messages | 말풍선 하나. AI 답은 blocks(JSON) | F1, F5 | messages 배열의 원소 |
| tool_calls | 도구 실행 기록 = 진행 카드 데이터 | F4 | 진행 카드 state |
| memories | 기억 한 줄 + 뜻 검색용 벡터 | F3 | 기억 카드 |

## 컬럼 결정과 이유
- id는 UUID: 프론트에서 낙관적 업데이트(먼저 그리고 나중에 확정)할 때 충돌 없음.
- messages.blocks(JSONB) + plain_text: 화면은 blocks로 그리고, LLM에 다시 넣거나 검색할 땐 plain_text 사용.
  - user 메시지: blocks = [{"type":"text","text":"..."}]
- role은 user | assistant만: 도구 결과는 tool_calls에 따로 저장하고, LLM 컨텍스트 만들 때 messages + tool_calls를 합쳐 재구성.
- messages.status: 스트리밍 중 끊기거나 중단(F1-06)해도 부분 답변 보존.
- conversations.summary + summary_until_message_id: F1-05 압축. "이 메시지까지는 요약으로 대체".
- memories.embedding vector(1536): OpenAI text-embedding-3-small 기준. 모델 바꾸면 차원 변경 + 재임베딩 필요.
- memories는 하드 삭제(F3-05): 사용자가 지우라 하면 진짜 지움.

## 인덱스·제약
| 대상 | 내용 | 이유 |
|---|---|---|
| conversations | UNIQUE(user_id) WHERE type='main' (부분 인덱스) | 메인 대화는 사용자당 1개 보장 |
| messages | INDEX(conversation_id, created_at DESC) | 최근 30개, 무한 스크롤(F1-04) |
| tool_calls | INDEX(message_id) | 메시지별 진행 카드 조회 |
| memories | INDEX(user_id, category) | 기억 페이지 필터 칩 |
| memories | HNSW(embedding vector_cosine_ops) | 의미 검색(F3-02) 빠르게 |
| CHECK | type, role, status, category 값 제한 | 잘못된 값 방지 (enum 대신 CHECK: 값 추가가 쉬움) |
| FK | messages→conversations ON DELETE CASCADE, tool_calls→messages CASCADE, memories.source_message_id ON DELETE SET NULL | 대화 지워도 기억은 남김 |

## 주요 쿼리 (기능 ↔ SQL)
- F1-01 메인 대화: SELECT ... FROM conversations WHERE user_id=$1 AND type='main' (없으면 INSERT)
- F1-04 더보기: SELECT ... FROM messages WHERE conversation_id=$1 AND created_at < $cursor ORDER BY created_at DESC LIMIT 30
- F3-02 기억 검색: SELECT id, content, 1 - (embedding <=> $q) AS score FROM memories WHERE user_id=$1 ORDER BY embedding <=> $q LIMIT 5  → score 0.75 미만은 버림
- FC2 중복 검사: 위 쿼리 LIMIT 1, score > 0.9 이면 갱신 또는 건너뜀

## 2단계 테이블 (자리만)
| 테이블* | 용도 |
|---|---|
| projects | F2 프로젝트 (conversations.project_id 추가) |
| pending_actions | F6 승인 대기 (tool_call_id, status pending/approved/rejected/expired, expires_at) |
| connected_accounts | F7 OAuth (provider, 암호화된 token, scopes) |
| scheduled_tasks | F8 예약 (cron, prompt, next_run_at, status) |
| skills | F9 스킬 (name, description, content) |

## 실행
```
make db                                   # pgvector 컨테이너
cd apps/api
uv run alembic revision --autogenerate -m "init schema"
# 생성된 마이그레이션 맨 위에 op.execute("CREATE EXTENSION IF NOT EXISTS vector") 추가
uv run alembic upgrade head
uv run python -m app.db.seed              # 기본 user 1명 + main 대화 생성
```

## 테스트
- psql에서 \d messages 로 컬럼·인덱스 확인
- main 대화 2번 INSERT → 두 번째가 UNIQUE 위반으로 실패해야 정상
- 임의 벡터로 memories 3개 넣고 유사도 검색 순서 확인

## 다음
Step 3: FastAPI 뼈대 + LLM 채팅 API + 최소 채팅 UI
