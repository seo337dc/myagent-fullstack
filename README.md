# MyAgent

대화를 기억하고 도구를 쓰는 개인 AI 에이전트 웹앱

## 기술 스택

| 영역 | 스택 |
| --- | --- |
| 프론트엔드 | Next.js (App Router) + TypeScript + Tailwind CSS |
| 백엔드 | FastAPI + Python 3.12 + Pydantic + uv |
| 데이터베이스 | PostgreSQL 16 + pgvector |
| 스트리밍 | SSE (Server-Sent Events) |

## MVP 범위

- 단일 대화 스레드
- 자동 기억
- 도구 호출
- 리치 블록 (text / table / summary / links)
- 웹 검색·페이지 읽기 (Tavily, 키 없으면 가짜 결과)
- 이후: 프로젝트·승인·예약 작업·스킬(2단계), 페이지·Home 패널·브라우저 골격(3단계)

## 폴더 구조

```
myagent/
├── apps/
│   ├── web/        # Next.js 프론트엔드 (S1 채팅, S2 기억 + mock-api)
│   └── api/        # FastAPI 백엔드 (에이전트 루프, 기억, 도구)
├── infra/          # 테스트 DB 초기화 SQL
└── docs/           # 기능 명세, 설계 문서, 프롬프트, 변경 기록
```

## 실행 방법

```bash
cd apps/web
pnpm install
pnpm dev
```

## 진행 상황

- [x] 설계 문서
- [x] DB 스키마
- [x] API 명세
- [x] S1 채팅 UI (mock)
- [x] FastAPI 뼈대
- [x] 에이전트 루프
- [x] 기억 · 기억 화면 (S2)
- [x] 2단계: 프로젝트, 승인 카드, 예약 작업, 스킬, 긴 대화 요약 (PR #2, 머지 대기)
- [x] 3단계: 페이지(F12), Home 패널(F11), 브라우저 에이전트 골격(F10), 승인 24시간 만료 (PR #3, 머지 대기)
- [ ] F7 계정 연동 (설계만, OAuth 키 필요)

## 문서

### 제품
- [기능 정의서](docs/product/feature-map-v1.md)
- [기능 명세서](docs/product/feature-spec-v1.md)
- [기능 명세 (표 형식)](docs/product/functional-spec-v1.md)

### 설계
- [폴더 구조 v1](docs/design/step1-structure-v1.md) · [v2 (현재)](docs/design/step1-structure-v2.md)
- [플로차트](docs/design/flowcharts-v1.md)
- [와이어프레임](docs/design/wireframes-v1.md)
- [DB 스키마](docs/design/step2-db-schema-v1.md) · [DBML](docs/design/step2-db-schema-v1.dbml)
- [API 명세](docs/design/step3-api-spec-v1.md)
- [2단계 완료 기록 (F2·F6·F8·F9·F1-05, F7 설계)](docs/design/stage2-complete-v1.md)
- [3단계 완료 기록 (F10·F11·F12, 승인 만료)](docs/design/stage3-complete-v1.md)

### 기타
- [개발 프롬프트 v2 (현재 기준)](docs/prompts/dev-prompt-v2.md) · [v1](docs/prompts/dev-prompt-v1.md)
- [변경 기록](docs/CHANGELOG.md)

## 실행

```bash
cp apps/api/.env.example apps/api/.env   # LLM_PROVIDER(fake|openai|anthropic|gemini|ollama), 키들. 카드 없이: gemini 무료 키 또는 ollama (docs/design/llm-providers-gemini-ollama-v1.md)
make db && make migrate                  # Postgres + pgvector (docker-compose)
make api                                 # :8000
make web                                 # :3000
make test                                # pytest
```
