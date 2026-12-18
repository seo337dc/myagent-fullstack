# S2-1 F2 프로젝트 백엔드(Backend) 설계 메모 (V1)

2026-12-18, 2단계 오토파일럿. 기준: functional-spec-v1 F2 "생성/이름변경/보관, 프로젝트별 대화+파일, 메모리는 공통".
이번 단계 범위: 프로젝트 CRUD + 프로젝트별 대화 스레드(thread) + 지침(instructions) 주입. 파일(files)은 범위 밖(3단계 후보).

## 1. 한눈에 (프론트 비유)

```
사이드바(Sidebar)          라우트(Route)             BE
 ├ 메인 대화  ──────────▶ /                ──▶ conversations(type=main)  1개
 ├ 프로젝트 A ──────────▶ /projects/A      ──▶ projects A ─1:1─▶ conversations(type=project)
 └ 프로젝트 B ──────────▶ /projects/B      ──▶ projects B ─1:1─▶ conversations(type=project)
                                                기억(memories)은 모두 공통 (user 단위)
```

- 프로젝트 = "자기 채팅방 + 자기 지침(system prompt 추가분)을 가진 폴더". React로 치면 같은 `<ChatView>` 컴포넌트에 `conversationId` prop만 다르게 넘기는 것.
- 지침(instructions) = 그 방에서만 쓰는 전역 CSS 같은 것: 시스템 프롬프트 뒤에 붙는다.

## 2. DB (Alembic 0002)

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | uuid PK | |
| user_id | uuid FK users (cascade) | 단일 사용자지만 스키마는 다중 사용자 대비 |
| conversation_id | uuid FK conversations (cascade), unique | 프로젝트 전용 대화 1:1 |
| name | text not null | 1~60자 |
| instructions | text not null default '' | 0~4000자 |
| archived_at | timestamptz null | 보관(archive) 시각. null = 활성 |
| created_at / updated_at | timestamptz | updated_at = 마지막 메시지 시각도 반영(사이드바 정렬) |

인덱스: `ix_projects_user_updated (user_id, updated_at)`.

## 3. API

| 메서드 | 경로 | 설명 | 오류 |
|---|---|---|---|
| GET | /api/projects?include_archived=false | 목록, updated_at 최신순 | |
| POST | /api/projects | {name, instructions?} → 201 | 422 VALIDATION_ERROR |
| GET | /api/projects/{id} | 단건 | 404 PROJECT_NOT_FOUND |
| PATCH | /api/projects/{id} | {name?, instructions?, archived?} | 404, 422 |
| DELETE | /api/projects/{id} | 204, 대화·메시지 함께 삭제 | 404 |
| GET | /api/projects/{id}/messages | A2와 같은 페이지 형식 | 404 |
| POST | /api/projects/{id}/stream | A3와 같은 SSE | 404, 409 PROJECT_ARCHIVED |
| POST | /api/chat/stream | body에 project_id(선택) 추가. 없으면 메인 대화 | 위와 같음 |
| GET | /api/chat/messages?project_id= | 선택. 없으면 메인 대화 | 404 |

멈춤(A4 /api/chat/stop)은 message_id 기준이라 그대로 공용.

## 4. 레이어

```
routers/projects.py ─▶ ProjectService ─▶ ProjectRepository (InMemory | Postgres)
        │                    └──────────▶ MessageRepository.create_conversation / delete_conversation
        └─(messages, stream)─▶ ChatService(list_messages, start_stream에 conversation 인자)
ChatService ─▶ ProjectService.resolve(project_id) → (conversation_id, instructions)
agent/context.build_messages(history, memories, project=...) → 시스템 프롬프트에 "프로젝트 지침" 섹션
```

## 5. 결정 (Decisions)
- 동시 답변은 여전히 앱 전체 1개(StreamRegistry 공용). 단일 사용자 앱이라 단순함 우선.
- 보관된 프로젝트는 읽기 전용: 메시지 조회는 되고 새 질문은 409 PROJECT_ARCHIVED.
- 삭제는 하드 삭제(hard delete). 기억은 공통이라 지우지 않음.
- InMemory 메시지 저장소는 대화별로 분리(이전엔 conversation_id를 무시했음 → 버그 예방).
- 시드 메시지(seed)는 메인 대화에만.
