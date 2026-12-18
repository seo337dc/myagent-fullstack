# S2-2 F2 프로젝트 프론트엔드(Frontend) 메모 (V1)

2026-12-18, 2단계 오토파일럿. BE는 S2-1(stage2-s2-1-projects-v1.md).

## 화면 구조
```
layout
 ├ Sidebar
 │   ├ 💬 대화 · 🧠 기억 · ⏰ 예약 작업*
 │   └ 📁 프로젝트 [+]  ← useProjects() (GET /projects, 최근 대화순)
 │        + 클릭 → 이름 입력 → Enter → useCreateProject() → router.push(/projects/{id})
 └ main
     ├ /                → <ChatView/>                         (메인 대화)
     └ /projects/[id]   → <ProjectView key={id}>
                            ├ useProject(id)  (GET /projects/{id})
                            ├ <ChatView projectId title headerRight readOnly/>   ← 같은 컴포넌트 재사용
                            └ <ProjectSettings/> 오른쪽 패널: 이름·지침 저장, 보관, 삭제
```

## 데이터 흐름 (TanStack Query 캐시 키)
| 키 | 내용 | 무효화(invalidate) 시점 |
|---|---|---|
| ["projects"] | 사이드바 목록 | 생성·수정·삭제, 프로젝트에서 답변이 끝났을 때(최근순 재정렬) |
| ["projects", id] | 단건 | 수정 시 setQueryData, 삭제 시 remove |
| ["chat","messages", id 또는 "main"] | 대화 페이지 | 프로젝트 삭제 시 remove |

## 결정
- 대화 API는 `/chat/messages?project_id=`·`/chat/stream {project_id}`를 사용 → useMessages/useChatStream에 인자 하나만 추가(기존 훅 재사용). 실제 BE는 `/projects/{id}/messages|stream`도 지원.
- `key={id}`로 프로젝트를 바꾸면 ChatView를 새로 마운트(remount) → 이전 프로젝트의 live 메시지가 섞이지 않음.
- 보관된 프로젝트: 입력창 대신 노란 안내 + [보관 해제]. 삭제는 window.confirm 한 번.
- mock-api: store.projects + store.threads(프로젝트별 메시지), PROJECT_NOT_FOUND·PROJECT_ARCHIVED 흉내.
- types/api.gen.ts는 서버 없이 `app.openapi()`를 파일로 뽑아 openapi-typescript로 생성.
