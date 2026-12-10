# Step 3. API 명세서 v1 (2026-12-10)
기준: step1-structure-v2, step2-db-schema-v1, functional-spec-v1. 범위: MVP (F1, F3, F4, F5). 로그인 없음, 사용자 1명 고정.

## 0. 공통 규칙
| 항목 | 규칙 | 프론트로 치면 |
|---|---|---|
| Base URL | `http://localhost:8000/api` (헬스체크만 `/health`) | `NEXT_PUBLIC_API_URL` |
| 형식 | 요청·응답 JSON, 필드명 snake_case | 생성된 TS 타입이 그대로 snake_case |
| 시간 | ISO 8601 UTC (`2026-12-10T08:30:00Z`), 화면에서 로컬 변환 | `new Date(str)` |
| ID | UUID 문자열 | key prop |
| 페이지네이션 | 커서 기반 `before` + `limit`, 응답에 `next_cursor` (없으면 null) | useInfiniteQuery의 getNextPageParam |
| 타입 공유 | FastAPI가 `/openapi.json` 생성 → `make gen-types` → `apps/web/types/api.gen.ts` | 백엔드가 타입을 만들어 줌 |
| CORS | `http://localhost:3000` 허용 | - |
| 스트리밍 | POST + SSE (`text/event-stream`). 브라우저 EventSource는 POST 불가라 `fetch` + `ReadableStream`으로 읽음 | `useChatStream` 훅 |

### 공통 오류 형식
```json
{ "error": { "code": "MESSAGE_EMPTY", "message": "메시지를 입력해 주세요." } }
```
| HTTP | code | 언제 |
|---|---|---|
| 400 | MESSAGE_EMPTY | 공백만 있는 메시지 (F1-02) |
| 400 | MESSAGE_TOO_LONG | 8,000자 초과 |
| 404 | NOT_FOUND | 없는 기억 id |
| 409 | STREAM_IN_PROGRESS | 답변 생성 중 또 전송 |
| 422 | VALIDATION_ERROR | Pydantic 검증 실패 (FastAPI 기본 형식을 위 형식으로 변환) |
| 500 | INTERNAL_ERROR | 서버 예외 |
| 503 | DB_UNAVAILABLE | DB 연결 실패 → 재시도 배너 (F1-01) |

## 1. 엔드포인트 한눈에
| # | Method | Path | 기능 ID | 설명 | 화면 |
|---|---|---|---|---|---|
| A1 | GET | /health | - | 서버·DB 상태 | - |
| A2 | GET | /api/chat/messages | F1-01, F1-04 | 메인 대화 + 메시지 목록 (없으면 대화 생성) | S1 |
| A3 | POST | /api/chat/stream | F1-02, F1-03, F4, F5 | 메시지 전송 → SSE로 답변 | S1 |
| A4 | POST | /api/chat/stop | F1-06 | 진행 중 답변 중단 | S1 |
| A5 | GET | /api/memories | F3-04, F3-07 | 기억 목록·필터·의미 검색 | S2 |
| A6 | PATCH | /api/memories/{id} | F3-06 | 기억 수정 (재임베딩) | S2 |
| A7 | DELETE | /api/memories/{id} | F3-05 | 기억 삭제 (하드 삭제) | S2 |

F1-05 압축, F3-01 자동 추출, F3-02 기억 주입, F3-03 memory_write는 서버 내부 동작이라 엔드포인트 없음.

## 2. 메시지 전송 흐름
```mermaid
sequenceDiagram
  participant W as Web (S1)
  participant A as API
  participant L as LLM
  participant D as DB
  W->>A: POST /api/chat/stream {text}
  A->>D: user 메시지 저장, assistant 메시지(status=streaming) 생성
  A-->>W: 헤더 X-Message-Id (assistant id)
  loop 최대 10회
    A->>L: 컨텍스트 + 도구 목록
    L-->>A: tool_call (web_search 등)
    A-->>W: event tool_start
    A->>A: 도구 실행 (30초 타임아웃)
    A-->>W: event tool_result
  end
  L-->>A: respond(blocks)
  A-->>W: text_delta… / block…
  A->>D: blocks 저장, status=complete
  A-->>W: event done
  A->>A: (백그라운드) 기억 추출 FC2
```

## 3. 엔드포인트 상세

### A1. GET /health
200
```json
{ "status": "ok", "db": "ok", "version": "0.1.0" }
```
DB 실패 시 503, `"db": "error"`.

### A2. GET /api/chat/messages
쿼리
| 이름 | 타입 | 기본 | 설명 |
|---|---|---|---|
| before | string(커서) | 없음 | 이 커서보다 오래된 것. 첫 진입은 생략 |
| limit | int 1~50 | 30 | 개수 |

200
```json
{
  "conversation_id": "c1…",
  "messages": [
    {
      "id": "m1…",
      "role": "user",
      "blocks": [{ "type": "text", "text": "이번 주말 서울 날씨 어때?" }],
      "status": "complete",
      "tool_calls": [],
      "created_at": "2026-12-10T08:30:00Z"
    },
    {
      "id": "m2…",
      "role": "assistant",
      "blocks": [
        { "type": "text", "text": "토요일은 맑고 일요일은 흐려요." },
        { "type": "table", "title": "주말 날씨", "columns": ["요일","날씨","기온"],
          "rows": [["토","맑음","18°"],["일","흐림","16°"]] }
      ],
      "status": "complete",
      "tool_calls": [
        { "id": "t1…", "name": "web_search", "status": "success",
          "summary": "검색 완료 (5건)", "duration_ms": 1830 }
      ],
      "created_at": "2026-12-10T08:30:04Z"
    }
  ],
  "next_cursor": "MjAyNi0xMi0xMFQwODozMDowMFp8bTEuLi4="
}
```
- messages는 **오래된 → 최신** 순 (화면에 그대로 붙이기 쉽게). 서버는 DESC로 조회 후 뒤집음.
- 커서 = `created_at|id`를 base64. 같은 시각 메시지도 안전.
- tool_calls는 진행 카드 다시 그리기용 요약만 (input/output 원본은 안 보냄).
- 날씨 값은 예시용.

### A3. POST /api/chat/stream
요청
```json
{ "text": "이번 주말 서울 날씨 어때?", "client_id": "tmp-123" }
```
| 필드 | 필수 | 설명 |
|---|---|---|
| text | O | 1~8,000자, 앞뒤 공백 제거 |
| client_id | X | 프론트 낙관적 말풍선 id. 응답 헤더로 돌려줘서 실제 id로 교체 |

응답 헤더
| 헤더 | 값 |
|---|---|
| Content-Type | text/event-stream |
| X-User-Message-Id | 저장된 user 메시지 id |
| X-Message-Id | 생성 중인 assistant 메시지 id |
| Cache-Control | no-cache |

SSE 이벤트 (6종)
| event | data | 화면 |
|---|---|---|
| tool_start | `{ "id", "name", "input_summary" }` | 진행 카드 "웹 검색 중…" |
| tool_result | `{ "id", "status": "success"\|"error", "summary" }` | "검색 완료 (5건)" / 실패 표시 |
| text_delta | `{ "block_index", "text" }` | 해당 text 블록에 글자 추가 |
| block | `{ "block_index", "block" }` | 표·요약·링크 카드 추가 |
| done | `{ "message_id", "status": "complete"\|"stopped"\|"partial" }` | 입력창 활성. partial = 루프 10회 초과 (F4-04) |
| error | `{ "code", "message", "retryable" }` | "다시 시도" 버튼 (F1-03) |

스트림 예시 (실제 전송 그대로)
```
event: tool_start
data: {"id":"t1","name":"web_search","input_summary":"서울 주말 날씨"}

event: tool_result
data: {"id":"t1","status":"success","summary":"검색 완료 (5건)"}

event: text_delta
data: {"block_index":0,"text":"토요일은 맑고 "}

event: text_delta
data: {"block_index":0,"text":"일요일은 흐려요."}

event: block
data: {"block_index":1,"block":{"type":"table","title":"주말 날씨","columns":["요일","날씨","기온"],"rows":[["토","맑음","18°"],["일","흐림","16°"]]}}

event: done
data: {"message_id":"m2","status":"complete"}
```
규칙
- block_index로 순서 보장: text_delta와 block이 섞여도 화면은 index 순서로 그림.
- 15초마다 `: ping` 주석 줄 전송 (프록시 끊김 방지, 프론트 파서는 무시).
- 스트림 도중 실패: `error` 후 연결 종료, 메시지 status=error, 받은 부분은 저장.
- 스트림 시작 전 실패(빈 메시지, 진행 중 중복)는 SSE가 아닌 일반 JSON 오류(400/409).
- 클라이언트가 연결을 끊어도(탭 닫기) 서버는 stop과 같게 처리하고 부분 답변 저장.

### A4. POST /api/chat/stop
요청 `{ "message_id": "m2…" }` (X-Message-Id 값)
| 상황 | 응답 |
|---|---|
| 진행 중 → 중단 | 202 `{ "message_id", "status": "stopped" }`, 열린 스트림에는 `done(status=stopped)` |
| 이미 끝남 | 200 `{ "message_id", "status": "complete" }` (멱등: 두 번 눌러도 안전) |
| 없는 id | 404 NOT_FOUND |

### A5. GET /api/memories
쿼리
| 이름 | 타입 | 설명 |
|---|---|---|
| category | profile \| preference \| person \| ongoing | 필터 칩 (생략 = 전체) |
| q | string | 있으면 의미 검색 (F3-07), 유사도 0.75 이상만, 점수순 |
| before / limit | 커서 / 기본 50 | q 없을 때만 (최신순) |

200
```json
{
  "items": [
    { "id": "k1…", "category": "preference", "content": "답변은 한국어, 개발 용어는 영어 병기",
      "source": "auto", "score": null,
      "created_at": "2026-12-10T08:31:00Z", "updated_at": "2026-12-10T08:31:00Z" }
  ],
  "counts": { "profile": 3, "preference": 5, "person": 1, "ongoing": 2 },
  "next_cursor": null
}
```
- counts는 필터 칩 숫자 배지용.
- score는 q 검색일 때만 숫자 (0~1).
- embedding 벡터는 응답에 넣지 않음.

### A6. PATCH /api/memories/{id}
요청 (둘 중 하나 이상)
```json
{ "content": "답변은 한국어로", "category": "preference" }
```
200 수정된 기억 1건 (A5 items 원소 형식). content가 바뀌면 서버가 재임베딩, source는 `manual`로 변경. 빈 content → 422.

### A7. DELETE /api/memories/{id}
204 (본문 없음). 없는 id → 404. 확인 모달은 프론트 몫.

## 4. 블록 스키마 (Pydantic = TS 유니온)
| type | 필드 | 제약 | 기능 |
|---|---|---|---|
| text | text | 1~4,000자, 마크다운 일부 | F5-02 |
| table | title, columns[], rows[][] | 열 2~8, 행 1~50, 각 행 길이 = 열 수 | F5-03 |
| summary | title, markdown | markdown 20,000자 이하 | F5-04 |
| links* | items[{url, label, image_url?}] | 1~10개, http(s)만 | F5-05 (P1) |

- 알 수 없는 type은 프론트에서 text로 대체 (F5-06). 서버는 respond 검증 실패 시 LLM에 오류 돌려 1회 재시도, 그래도 실패면 plain_text를 text 블록으로 저장.
- TS 쪽: `type Block = TextBlock | TableBlock | SummaryBlock | LinksBlock` (type 필드로 구분되는 discriminated union → switch로 렌더러 선택).

## 5. 프론트 연결 요약
| 화면 동작 | 호출 | 훅 (예정) |
|---|---|---|
| S1 진입 | A2 | `useMessages` (useInfiniteQuery) |
| 위로 스크롤 | A2 `before=next_cursor` | 같음 |
| 전송 | A3 | `useChatStream` |
| 중단 버튼 | A4 | `useChatStream().stop()` |
| S2 진입·필터·검색 | A5 | `useMemories` |
| 편집 / 삭제 | A6 / A7 | `useUpdateMemory` / `useDeleteMemory` (성공 시 목록 invalidate) |

## 6. 2단계 자리 (지금은 만들지 않음)
| Path* | 기능 |
|---|---|
| /api/projects, /api/projects/{id}/messages, /api/projects/{id}/stream | F2 |
| /api/approvals/{id} (approve/reject) + SSE `approval_required` 이벤트 | F6 |
| /api/accounts/google/connect, /callback | F7 |
| /api/tasks | F8 |
| /api/skills | F9 |
대화 API를 `/api/conversations/{id}/…`로 일반화할지는 F2 때 결정 (지금은 main 고정이라 `/api/chat`이 단순).

## 7. 테스트 (pytest + httpx)
- A2: 첫 호출에 main 대화 생성, 두 번째 호출에 같은 conversation_id.
- A2: 메시지 35개 → limit 30 + next_cursor, 다음 페이지 5개 + null.
- A3: 빈 text → 400 MESSAGE_EMPTY. 스트림 중 재전송 → 409.
- A3: LLM을 가짜(fake)로 바꿔 이벤트 순서 tool_start → tool_result → text_delta → block → done 확인.
- A4: 중단 후 메시지 status=stopped, 부분 blocks 저장. 두 번 호출 → 200.
- A5~A7: 수정 시 updated_at 변경·source=manual, 삭제 후 404.

## 다음
Step 4: FastAPI 뼈대 + A1·A2·A3(가짜 LLM → 실제 LLM) + 최소 채팅 UI
