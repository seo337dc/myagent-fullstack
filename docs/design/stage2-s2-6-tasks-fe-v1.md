# S2-6 F8 예약 작업 FE (Scheduled Tasks UI) v1

## 구조 (Component tree)
```
/tasks (page)
└─ TaskView ── useTasks (15초 polling)
   ├─ TaskForm ── useCreateTask   (daily/interval/once)
   └─ TaskItem[] ── useUpdateTask(일시정지·재개) / useRunTask / useDeleteTask / useTaskRuns(펼칠 때만)
```

## 프론트 비유
| BE 개념 | 프론트 비유 |
|---|---|
| Scheduler tick(20초) | `setInterval` 로 도는 cron. FE는 그 결과를 15초마다 refetch(polling) |
| 변경 후 `invalidateQueries(["tasks"])` | 목록·실행 기록 캐시를 한 번에 무효화 |
| `needs_approval` 실행 상태 | 승인 필요 도구는 예약 안에서 실행 안 함 → 안내만 기록 |

## 결정
- 시각은 모두 서울 시간 입력. once는 `YYYY-MM-DDTHH:mm:00+09:00`로 전송(BE가 tz 필요).
- 실행 기록은 펼칠 때만 요청(enabled 플래그). "지금 실행" 성공 시 자동으로 펼침.
- 삭제는 `window.confirm`. done 상태는 재개 버튼 숨김(BE 409 회피).
- mock-api: /mock-api/tasks, /[id], /[id]/run, /[id]/runs (BE와 같은 응답 모양).
- 타입은 types/api.ts에 수기 추가(BE schemas/tasks.py와 1:1). gen 타입은 S2-8에서 일괄 재생성.
