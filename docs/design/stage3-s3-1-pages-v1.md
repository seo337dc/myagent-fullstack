# S3-1 F12 페이지 생성 설계 메모 (V1)

## 흐름
```
사용자 "제주 여행 계획 페이지 만들어 줘"
  → LLM: page_create(title, html)           ← HTML은 LLM이 통째로 작성
  → PageService.create: sanitize_html → pages 저장 (Alembic 0006)
  → ToolOutput.blocks=[PageBlock]           ← 루프가 모아 둠
  → LLM: respond([text])
  → SSE: text_delta… → block(page) → done   ← 페이지 카드는 서버가 마지막에 붙임
FE: PageCard 클릭 → /p/[id] → GET /api/pages/{id} → <iframe srcDoc sandbox="">
```
프론트 비유: page_create = 서버 쪽 "파일 저장 + 링크 발급" mutation, sanitize = DOMPurify, iframe sandbox = 남의 HTML을 격리하는 샌드박스 컴포넌트.

## 테이블 pages (0006)
| 컬럼 | 타입 | 비고 |
|---|---|---|
| id | UUID PK | URL /p/{id} |
| user_id | UUID FK users | |
| title | varchar(200) | |
| html | text | 정리된 HTML (최대 200,000자 입력) |
| created_at/updated_at | timestamptz | 인덱스 (user_id, created_at) |

## API
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET | /api/pages | 목록 (html 제외) |
| GET | /api/pages/{id} | 한 개 (html 포함) |
| GET | /api/pages/{id}/html | HTML 그대로 + CSP `sandbox; default-src 'none'…` (공유용) |
| DELETE | /api/pages/{id} | 삭제 |

## HTML 정리 규칙 (app/pages/sanitize.py)
- 내용까지 삭제: script, iframe, frame(set), object, embed, applet, noscript, template
- 태그만 삭제(글 유지): base, link, meta, form, input, button, textarea, select, option
- 속성 삭제: on*, srcdoc, formaction, style의 expression()/javascript:/@import
- URL 속성(href, src, action…)의 javascript:/vbscript:/data: 삭제, 단 img src의 data:image/(png|jpeg|gif|webp) 허용
- 주석 삭제. 정리 후 비면 422 → 도구 실패로 LLM에 알림

## 블록
- `PageBlock {type:"page", page_id, title, url}`: 저장·SSE용(EventBlock/StoredBlock). LLM respond 스펙(Block)엔 없음.
- 대화 기록을 LLM에 넘길 때 `[페이지: 제목 /p/id]`로 펼침.

## FE
- components/blocks/PageCard, components/pages/{PageList,PageViewer}, hooks/usePages, /p, /p/[id], 사이드바 📄 페이지, mock-api/pages, 가짜 시나리오 "…페이지 만들어 줘".

## 테스트 (tests/test_pages.py, 메모리+Postgres)
- sanitize 단위, page_create → page 블록·저장 메시지·목록·HTML·CSP·삭제·404, 정리 후 빈 페이지 거절.
