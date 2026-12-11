# Step 4-5 ~ 4-7 구현 기록 V1 — MVP 기능 완성 (2026-12-11)

## MVP 기능 체크
| 기능 | 내용 | 상태 |
|---|---|---|
| F1 단일 대화 | S1 채팅, 기록 페이지네이션, 멈춤, 재시작해도 유지 | 완료 |
| F3 자동 기억 | 답변 뒤 자동 추출, "기억해 줘" 저장, 의미 검색, 대화에 주입, S2 화면 | 완료 |
| F4 도구 호출 | 시간, web_search, web_fetch, memory_search, memory_write + 진행 카드 | 완료 |
| F5 리치 블록 | text, table, summary, links (지어낸 URL 거절) | 완료 |

## 기억 흐름 (F3)
```
 사용자: "땅콩 알레르기 있어"
   │
   ├─(1) 질문 전에) memory.search(질문, k=5) ─▶ 시스템 프롬프트에 "기억하는 것" 주입
   │
   ├─(2) 에이전트 루프 ─ 필요하면 memory_search / memory_write 도구
   │
   └─(3) done 보낸 뒤, 뒤에서(background task)
         Extractor.extract(사용자 말)
            ├ 가짜 LLM 모드: RuleExtractor (말투 패턴)
            └ 실제 LLM 모드: LLMExtractor (save_memories 도구로 답하게)
         → 임베딩 → 비슷한 기억(≥0.9) 있으면 갱신, 없으면 추가
```

| 구성 | 실제 | 키 없을 때 |
|---|---|---|
| 임베딩 | OpenAI text-embedding-3-small (1536) | FakeEmbedder (글자 조각 해시) |
| 검색 | pgvector 코사인 거리 + HNSW | 파이썬 코사인 (메모리 저장소) |
| 추출 | LLMExtractor | RuleExtractor |

## API (A5~A7)
| API | 동작 |
|---|---|
| GET /api/memories?category=&q=&before=&limit= | 목록(최신순, 커서) / q 있으면 의미 검색(점수순) + counts |
| PATCH /api/memories/{id} | 내용·분류 수정 → 재임베딩, source=manual. 빈 내용 422 |
| DELETE /api/memories/{id} | 204, 없으면 404 |

## S2 /memory 화면
```
┌ 기억                           [🔎 기억 검색 (뜻으로 찾아요)] ┐
│ [전체 3][프로필 2][선호 1][사람 0][진행 중 0]               │
│ ┌ 땅콩 알레르기가 있음            프로필 · 12/11 ┐          │
│ │                                  자동 · 42%    │          │
│ │                                 [편집][삭제]   │          │
│ └────────────────────────────────────────────────┘          │
│ 삭제 → 확인 모달 / 편집 → 글 + 분류 select / 빈 상태 안내    │
└──────────────────────────────────────────────────────────────┘
```
- `useMemories(category, q)` = useInfiniteQuery, queryKey에 필터·검색어 → 바뀌면 자동 재요청
- 검색은 0.4초 debounce, 수정·삭제 성공 시 `["memories"]` invalidate
- 가짜 서버(mock-api)에도 A5~A7 추가 → 백엔드 없이도 화면 개발 가능

## 웹 도구 + links (4-7)
| 도구 | 실제 | 키 없을 때 |
|---|---|---|
| web_search | Tavily (TAVILY_API_KEY) | 가짜 결과 (example.com) |
| web_fetch | httpx로 열고 HTML → 본문 글 (8,000자) | 같음 (키 불필요) |

- **SSRF 방지**: web_fetch는 localhost·사설망(10.x, 192.168.x…)·file: 주소를 막음
- **지어낸 링크 방지**: links 블록 URL은 사용자 말·도구 결과에 나온 것만 허용, 아니면 LLM에게 되돌림
- links URL은 http(s)만 (javascript: 차단)

## 결정과 이유
| 결정 | 이유 |
|---|---|
| 기억 최소 유사도 0.3 (명세 0.75에서 변경, 설정 MEMORY_MIN_SCORE) | text-embedding-3 계열은 관련 문장도 0.3~0.6대가 흔함 |
| 추출은 답변 뒤 background | 사용자가 기다리지 않게 (Hark처럼 조용히 쌓임) |
| 중복은 0.9 이상이면 갱신 | 같은 말을 여러 번 해도 기억이 늘지 않게 |
| Tavily | LLM용 검색 API, 무료 키, 요청 하나로 제목·URL·요약 |

## 테스트 53개 (메모리 + Postgres 각각)
- 기억: 자동 추출, 질문은 저장 안 함, 중복 갱신, memory_write/search 도구, 필터·검색·수정·삭제·404·422, 페이지네이션, 프롬프트 주입
- 웹: links 시나리오, 지어낸 URL 거절 → 재작성, HTML → 글, 사설망 차단, Tavily 요청 형식
- 프론트: next build 통과 (/memory 포함), OpenAPI → `types/api.gen.ts` 생성

## 실제 키 넣고 확인할 것 (사용자 PC)
- `.env`: LLM_PROVIDER, OPENAI_API_KEY 또는 ANTHROPIC_API_KEY, TAVILY_API_KEY
- 기본 모델 이름(gpt-4.1-mini, claude-sonnet-4-5)이 계정에서 안 되면 .env에서 바꾸기
