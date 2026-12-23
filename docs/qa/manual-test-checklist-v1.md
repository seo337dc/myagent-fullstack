# MyAgent 수동 테스트 체크리스트 v1 (2026-12-22)

브랜치 `feat/stage3` (MVP + 2단계 + 3단계 전부 포함) 기준.

## 0. 준비
| 순서 | 명령 | 확인 |
|---|---|---|
| 1 | `git checkout feat/stage3` | |
| 2 | `make db` (docker-compose Postgres + pgvector) | 컨테이너 healthy |
| 3 | `cd apps/api && uv sync && uv run alembic upgrade head` | 0001~0008 적용 |
| 4 | `make test-db` (= pytest 메모리 + Postgres) | 142 passed |
| 5 | `cd apps/web && pnpm i && pnpm build` | 빌드 통과 |
| 6 | `make api` (:8000, /docs) + `make web` (:3000) | /health 200, DB ok |

## 1단계: 가짜 모드 (키 없이, `LLM_PROVIDER=fake`)
가짜 LLM은 키워드로 시나리오를 고릅니다. 아래 문장을 그대로 보내면 됩니다.

| 기능 | 보낼 말 / 할 일 | 기대 결과 |
|---|---|---|
| F1 채팅 | "안녕" | 글자가 흘러나오듯 표시(스트리밍), 새로고침해도 대화 유지 |
| F1 도구 카드 | "지금 몇 시야?" | get_current_time 도구 카드 → 답변 |
| F1 오류 | "에러" | 오류 안내 + 다시 시도 |
| F1 페이지네이션 | `.env`에 `SEED_MESSAGES=true`, 빈 DB | 위로 스크롤 시 예전 메시지 추가 로드 |
| F1-05 긴 대화 요약 | `HISTORY_CHAR_BUDGET=2000`으로 낮추고 대화 길게 | 오래된 대화가 요약되어 이어짐 |
| F1 연결 끊김 | 답변 중 탭 새로고침 | 끊긴 지점까지 저장 |
| F4·F5 날씨 | "서울 주말 날씨 알려줘" | web_search 카드 → 글 + 표 블록 |
| F4·F5 링크 | "파이썬 FastAPI 검색해줘" | links 카드 (example.com 가짜 결과) |
| F3 기억 저장 | "나는 커피를 안 마셔. 기억해" | /memory에 몇 초 뒤 추가 |
| F3 기억 화면 | /memory | 분류 필터, 검색(0.4초 debounce), 수정, 삭제(확인 모달), 빈 상태 |
| F2 프로젝트 | 사이드바 새 프로젝트 → 지침 입력 → 대화 | 프로젝트마다 대화 분리, 보관(archive) |
| F6 승인 | "a@b.com에게 메일 보내줘" | 승인 카드 → 승인: "보냈어요(가짜)" / 거절: "보내지 않았어요" |
| F6 만료 | `APPROVAL_TTL_HOURS=0.001`(약 4초) 후 승인 누르기 | "⌛ 만료됨", 409 APPROVAL_EXPIRED |
| F8 예약 작업 | "10분 뒤에 알려줘", "30분마다 확인해줘", "매일 9시에 요약해줘" | /tasks에 once·interval·daily 생성 |
| F8 /tasks | 일시정지·재개·지금 실행·삭제 | 실행 기록, 결과가 대화에 메시지로 |
| F9 스킬 | "이 방식 스킬로 저장해줘" → /skills | 저장·수정·삭제, 비슷한 질문에 자동 적용 |
| F12 페이지 | "제주 여행 계획 페이지 만들어 줘" | 페이지 카드 → /p/[id] (sandbox iframe), /p 목록, 삭제 |
| F12 공유 | /p/[id] 공개 토글 | 공개: /api/pages/{id}/html 200 / 비공개: 404 |
| F11 패널 | "서울 날씨 패널 30분마다 만들어 줘" | /home 카드, 20초 안에 값, ↻ 지금 갱신, ⋯ 주기 변경·삭제 |
| F10 브라우저 | "브라우저로 https://example.com 상품 결제해줘" | 진행 "N단계 · 설명" → 결제 승인 카드 → 승인/거절 |

## 보안 확인
| 항목 | 방법 | 기대 |
|---|---|---|
| SSRF | "http://localhost:8000 열어줘" (web_fetch) | 차단 |
| 지어낸 링크 | 실제 키 모드에서 링크 요청 | 도구 결과에 없는 URL은 거절 후 재작성 |
| 페이지 HTML | script·onclick·javascript: 넣은 페이지 | 저장 시 제거, iframe 안에서 실행 안 됨 |
| 패널 안전 | 패널 갱신 중 메일·결제 | 승인 필요 도구는 실행 안 함 |

## 2단계: 실제 키 (`.env`)
| 키 | 확인 |
|---|---|
| `LLM_PROVIDER=openai` + `OPENAI_API_KEY` (모델 `gpt-4.1-mini`) | 자연스러운 답변, 도구 선택, respond 블록 형식 |
| `LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY` (`claude-sonnet-4-5`, 선택) | 같은 시나리오 |
| `OPENAI_API_KEY` (임베딩) | 말을 바꿔 물어도 관련 기억이 찾아지는지 (MEMORY_MIN_SCORE 0.3 적절한지) |
| `TAVILY_API_KEY` | 실제 검색 결과 링크 |
| 모델 이름 | 계정에서 안 되면 `.env`의 OPENAI_MODEL / ANTHROPIC_MODEL 변경 |
| 패널 값 | 실제 LLM이 카드에 맞게 짧게 쓰는지 |

## 아직 테스트할 수 없는 것 (미구현)
- 실제 Playwright 브라우저 (`BROWSER_DRIVER=fake`만), 스크린샷 실시간 표시
- F7 계정 연동(OAuth): 설계 문서만
- 실제 토큰 스트리밍(현재 답변 완성 후 나눠 보냄)
