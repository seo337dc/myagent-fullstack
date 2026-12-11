# Step 4-2 ~ 4-4 백엔드 구현 기록 V1 (2026-12-11)

## 전체 그림
```
 Next.js (apps/web)                       FastAPI (apps/api)
 ┌──────────────┐  fetch + SSE   ┌──────────────────────────────────────────┐
 │ useChatStream ├──────────────▶│ routers/chat.py   (HTTP 입출력만)          │
 └──────────────┘               │   ▼                                        │
                                │ services/chat_service.py (검증·저장·스트림) │
                                │   ├─▶ agent/loop.py  LLM ⇄ 도구, 최대 10회   │
                                │   │     ├ llm/factory → fake|openai|anthropic│
                                │   │     └ tools/ 시간·검색·기억 + respond     │
                                │   ▼                                        │
                                │ repositories/  InMemory | Postgres          │
                                └───────────────────┬────────────────────────┘
                                                    ▼
                                       PostgreSQL 16 + pgvector (docker)
```

## 단계별
| 단계 | 한 일 | 교체 지점 |
|---|---|---|
| 4-2 | A1~A4, 에이전트 루프, 가짜 LLM, 메모리 저장소, 오류 형식, CORS | - |
| 4-3 | SQLAlchemy 모델 5개, Alembic 0001(부분 인덱스·HNSW·vector 확장), PostgresMessageRepository, /health DB 체크, 재시작 시 streaming→error 정리 | `DATABASE_URL` |
| 4-4 | OpenAI·Anthropic 어댑터, 시스템 프롬프트, 대화 조립(context.py) | `LLM_PROVIDER` + 키 |

## 결정과 이유
| 결정 | 이유 |
|---|---|
| 저장소를 Protocol(=TS interface)로 | 서비스 코드를 안 건드리고 메모리↔Postgres 교체, 테스트는 둘 다 실행 |
| text_delta마다 DB 저장 안 함 | 글자마다 UPDATE는 낭비. 도구·블록·끝·멈춤 때만 저장 |
| 연결 끊김 저장은 `CancelScope(shield=True)` | 취소된 요청 안에선 DB 저장도 취소됨 → 보호해야 'stopped'가 남음 |
| tool_calls에 call_id·seq·summary 추가 (스키마 v2) | 프론트가 쓰는 id는 LLM이 준 문자열, 순서·한 줄 요약 복원 필요 |
| LLM 항상 도구로 답하게 (`tool_choice` required/any) | 최종 답이 respond(blocks)로 와야 블록 검증 가능 |
| 키 없으면 FakeLLM | 앱은 언제나 켜지고, 프론트 개발은 키 없이도 가능 |
| respond 형식 오류 → LLM에 되돌려 재작성 | 화면엔 안 보이고 스스로 고치게 |

## 테스트 (30개)
- 같은 테스트를 memory / postgres 저장소로 각각 실행 (`make test-db`)
- 페이지네이션, 오류 코드 5종, SSE 순서, 도구 실패, LLM 오류, 최대 반복, 멈춤 202/200/404, 409, 재시작 후 기록 유지
- OpenAI·Anthropic 형식 변환 + SDK 응답을 흉내 낸 전체 루프

## 남은 것 (MVP)
- 4-5 F3 기억: 임베딩, memory_write/search 실제 구현, 답변 후 기억 추출, A5~A7
- 4-6 S2 /memory 화면
- 4-7 web_search/web_fetch 실제 연결 + links 블록, gen-types
- 실제 LLM은 키가 있어야 실행 확인 가능
