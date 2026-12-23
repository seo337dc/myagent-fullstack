# 3단계 완료 기록 (V1)

2026-12-18 ~ 2026-12-21, 브랜치 `feat/stage3`, draft PR #3. (S3-5 공유 토글은 이어서 진행)

## 흐름
```
채팅 ─ page_create ─▶ pages (sandbox iframe, /p/[id])
    ├─ panel_create ─▶ panels ─ Scheduler(15~1440분) ─▶ 에이전트가 값 갱신 ─▶ /home 카드
    ├─ browser_task ─▶ BrowserDriver(Fake / Playwright 자리) ─▶ SSE browser_progress
    │        └ browser_pay ─▶ F6 승인 카드 ─▶ (24시간 안에) 승인 ─▶ 실행 / 지나면 expired
```

## 만든 것
| 단계 | 기능 | 핵심 | 문서 |
| --- | --- | --- | --- |
| S3-1 | F12 페이지 | pages(0006), HTML 정리, iframe sandbox | stage3-s3-1-pages-v1 |
| S3-2 | F11 Home 패널 | panels(0007), Scheduler 재사용, /home | stage3-s3-2-panels-v1 |
| S3-3 | F10 브라우저 | BrowserDriver/Fake, 결제는 F6 승인 | stage3-s3-3-browser-v1 |
| S3-4 | F6 만료 | status=expired, APPROVAL_EXPIRED 409, TTL 설정 | 이 문서 |

## S3-4 결정
- 만료는 읽을 때 처리(lazy). 이유: 스케줄러 작업을 더 늘리지 않아도 되고, 사용자가 보는 시점에 항상 정확함.
- TTL은 `APPROVAL_TTL_HOURS`(기본 24, 명세값). DB 컬럼은 문자열이라 마이그레이션 없음.
- 만료 시 카드(ApprovalBlock) 상태도 같이 저장 → 새로고침해도 "만료됨".

## 프론트엔드 비유
만료는 로그인 세션 토큰의 `exp`와 같아요. 서버가 요청 시점에 `exp`를 비교해 거절하고, 화면은 "만료됨" 상태로 바꿔요.

## 검증
pytest 142개(메모리+Postgres), `pnpm build` 통과, gen-types 재생성.

## PC에서 할 일
`uv run alembic upgrade head`(0002~0007), 실제 키로 확인, PR #2 머지 후 PR #3 base를 main으로.
