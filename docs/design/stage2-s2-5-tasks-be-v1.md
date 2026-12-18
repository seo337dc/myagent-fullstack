# S2-5 F8 예약 작업 BE 설계 (v1, 2026-12-18)

프론트 비유: **setInterval 콜백이 사용자 입력 대신 `prompt`로 채팅 파이프라인을 돌리고, 결과를 대화 목록에 한 줄 추가**하는 것.

## 흐름
```
Scheduler(asyncio 루프, 20초마다)
   └─ TaskService.run_due(now)
        ├─ repo.due(now)  : status=active AND next_run_at <= now
        ├─ claim          : next_run_at을 먼저 다음 시각으로 옮김 (중복 실행 방지, 밀린 횟수는 1번만)
        └─ execute(task)  : run_agent(prompt) → 결과를 대상 대화에 assistant 메시지로 저장 → task_runs 한 줄
```

## 테이블 (Alembic 0004)
| 테이블 | 핵심 컬럼 | 메모 |
|---|---|---|
| scheduled_tasks | name, prompt, schedule_type(once/interval/daily), run_at, interval_minutes, daily_time(KST HH:MM), status(active/paused/done), next_run_at, last_run_at, conversation_id, project_id | 인덱스 (status, next_run_at). 프로젝트 삭제 시 CASCADE |
| task_runs | task_id, status(success/error/needs_approval), started_at, finished_at, message_id, summary | 작업 삭제 시 CASCADE, 메시지 삭제 시 SET NULL |

## API
| 메서드 | 경로 | 설명 |
|---|---|---|
| GET/POST | /api/tasks | 목록 / 생성 (project_id 주면 그 프로젝트 대화에 결과 저장) |
| GET/PATCH/DELETE | /api/tasks/{id} | 조회 / 이름·프롬프트·status(active↔paused) 수정 / 삭제 |
| POST | /api/tasks/{id}/run | 지금 실행 (일정은 그대로) |
| GET | /api/tasks/{id}/runs | 최근 실행 기록 |

도구 `schedule_create`(승인 불필요): 대화 중 "매일 8시에 …"로 예약. 가짜 LLM은 "N분마다 / N분 뒤 / 매일 N시"만 이해.

## 결정
- 시간은 `clock` 주입 → 테스트에서 가짜 시계. 매일 작업은 Asia/Seoul 기준.
- 서버가 꺼져 있던 동안 밀린 실행은 **한 번만** 실행(catch-up 1회). 재개(paused→active)는 지난 시각을 건너뜀.
- 예약 실행 중 승인이 필요한 도구(send_email)는 **실행하지 않고** 안내 메시지만 남김(`needs_approval`) — 사람이 없는 시간에 부작용을 내지 않기 위해.
- 예약 작업 안에서 `schedule_create` 호출 금지(ContextVar `IN_TASK`) — 무한 증식 방지. 작업은 최대 50개.
- 예약 실행은 StreamRegistry(동시 답변 1개)를 쓰지 않음 → 사용자가 채팅 중이어도 돌 수 있음.
- 스케줄러는 단일 프로세스 가정(`SCHEDULER_ENABLED`, `SCHEDULER_TICK_SECONDS`로 조정). 여러 서버로 늘릴 땐 DB 락 필요(범위 밖).
- 승인 후 새로고침/알림 등 푸시 알림은 범위 밖(결과는 대화에 쌓임).
