# S3-2 F11 Home 패널 설계·구현 메모 (V1)

2026-12-21 오토파일럿 실행. 브랜치 `feat/stage3`.

## 한 줄
패널 = **질문(prompt) + 갱신 주기(refresh_minutes)**. 시각이 되면 2단계 예약 작업 Scheduler가 같은 tick에서 `PanelService.refresh_due()`를 불러, 대화 없이 에이전트 루프를 돌리고 최종 블록(text/table/summary/links)만 패널에 저장한다. `/home`은 카드 그리드로 보여 준다.

## 흐름
```
[홈 + 새 패널] 또는 대화 "서울 날씨 패널 30분마다 만들어 줘" → panel_create 도구
        │  POST /api/panels  → status=pending, next_refresh_at=지금
        ▼
Scheduler tick (20초, 2단계 것 재사용: jobs=[tasks.run_due, panels.refresh_due])
        │  due(now) → claim(next_refresh_at=now+주기) → _refresh()
        ▼
run_agent(시스템 규칙 + "홈 카드 값을 짧게" 지시, 사용자=prompt)
        │  BlockEvent/TextDelta 모으기 · 승인 필요 도구(F6)면 중단 · 오류면 중단
        ▼
성공: status=ok, blocks 교체, last_refreshed_at   /  실패: status=error, error, blocks는 이전 값 유지
        ▼
FE /home: usePanels() 20초 polling (pending 있으면 5초) → PanelCard가 BlockRenderer로 그림, ↻ = POST /refresh
```

## 만든 것
| 구분 | 파일 | 내용 |
|---|---|---|
| DB | alembic/versions/0007_panels.py, db/models.py PanelRow | panels(title, prompt, refresh_minutes NULL=끔, blocks JSONB, status, error, last_refreshed_at, next_refresh_at), 인덱스 user_created·due |
| 저장소 | repositories/panel_repo.py, pg_panel_repo.py | Protocol + InMemory + Postgres, `due(now)` |
| 서비스 | services/panel_service.py | CRUD, refresh_due, refresh_now, _refresh (최대 12개) |
| API | routers/panels.py | GET·POST /api/panels, GET·PATCH·DELETE /{id}, POST /{id}/refresh |
| 스케줄러 | services/task_service.py Scheduler | `extra=[...]` 작업 목록 + `tick_once()` (테스트에서 직접 호출) |
| 도구 | tools/builtin.py register_panel_tool | panel_create(title, prompt, refresh_minutes) |
| 가짜 LLM | llm/fake.py | "패널/위젯 + 만들/추가" → panel_create ("N분마다", "N시간마다", "자동 갱신 없이") |
| FE | app/home, components/home/(HomeView, PanelCard, refresh.ts), hooks/usePanels.ts, lib/api.ts, types/api.ts, mock-api/panels/** | 카드 그리드, 새 패널 폼, ↻, ⋯ 메뉴(주기 변경·삭제), 사이드바 🏠 홈 |
| 테스트 | tests/test_panels.py | 6개 × (메모리, Postgres) = 12 |

## 결정 기록
- **주기 범위 15~1440분, 기본 60분.** 갱신마다 LLM을 부르므로 비용 때문에 15분 미만 금지. `null`이면 자동 갱신 끄고 ↻만.
- **새 테이블 + 2단계 Scheduler 재사용**(예약 작업 테이블에 끼우지 않음). 예약 작업은 "결과를 대화에 메시지로 남김", 패널은 "카드 값만 덮어씀"이라 저장 모양이 달라서. 시계·tick·claim 패턴은 같다.
- **결과는 대화에 남기지 않는다.** 홈 카드만 바뀐다 (테스트로 확인).
- **실패 시 이전 값 유지**(stale-while-error). 카드에 "갱신 실패: 이유"만 덧붙인다.
- **승인 필요 도구(send_email 등)는 패널 갱신에서 실행 안 함** → status=error "승인이 필요해서…". 사람 없이 돈·발송이 나가면 안 되니까.
- **갱신 안에서는 panel_create·schedule_create 막음** (IN_TASK contextvar 재사용) → 패널이 패널을 만드는 무한 증식 방지.
- **첫 값은 다음 tick(최대 20초)에 채운다.** 만들기 API가 LLM을 기다리지 않게(빠른 201). 수동 ↻만 기다렸다 결과 반환.
- **패널 지시문은 시스템 메시지에 덧붙임**(사용자 메시지 = prompt 그대로). 가짜 LLM 키워드 오작동도 막고, 실제 LLM에도 "짧게, 값만"을 규칙으로 줌.
- **FE는 SSE 대신 polling.** 패널 값은 분 단위로만 바뀌므로 React Query refetchInterval이 충분. pending이 있을 때만 5초로 빠르게.
- 순서 바꾸기(드래그)·패널 크기 조절은 이번 범위 밖 (만든 순서 고정).

## 프론트엔드 비유
- 패널 = 서버가 대신 돌리는 `useQuery({ queryFn: 에이전트에게 묻기, refetchInterval: refresh_minutes })`, 결과는 DB에 캐시.
- Scheduler.jobs = 여러 `setInterval` 콜백을 하나의 타이머에 묶은 것.
- stale-while-error = React Query가 refetch 실패해도 `data`는 이전 값을 유지하는 것과 같다.

## 검증
- pytest 129 통과 (메모리 + Postgres, 패널 테스트 12). Alembic 0007 up → down → up 확인.
- pnpm build 통과 (/home, mock-api/panels 3개). types/api.gen.ts 재생성.
- 실제 LLM·검색 키 없이 가짜 LLM으로만 확인. 실제 키로는 PC에서 확인 필요.
