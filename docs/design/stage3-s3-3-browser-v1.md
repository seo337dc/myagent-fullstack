# S3-3 F10 브라우저 에이전트 설계·골격 (V1)

2026-12-21 오토파일럿 실행. 브랜치 `feat/stage3`. **골격만** 만들었고, 실제 브라우저(Playwright)는 선택 설치 + 이후 과제.

## 한 줄
에이전트 루프가 `browser_task(goal, start_url)` 도구를 부르면 `BrowserDriver`가 한 단계씩 진행하고, 단계마다 `browser_progress` SSE 이벤트로 화면에 진행 상황을 보낸다. 돈이 나가는 **결제 단계에서는 멈추고**, `browser_pay` 도구(requires_approval)를 통해 2단계 F6 승인 카드로만 실행한다.

## 흐름
```
사용자 "브라우저로 shop.example.com 에서 상품 결제해 줘"
   ▼
LLM → browser_task(goal, start_url)
   ▼  driver.run() → BrowserStep 스트림
 open → read → click → payment(멈춤)
   │ 각 단계 → SSE browser_progress {id, step, kind, description, url, screenshot?}
   ▼
ToolResult "결제 단계에서 멈췄다: 12,000원" → LLM → browser_pay(merchant, amount)
   ▼ requires_approval → 루프 정지 → approval 카드(F6)
사용자 승인 → driver.pay() 실행 → 이어서 최종 답변 / 거절 → 결제 안 함
```

## 만든 것
| 구분 | 파일 | 내용 |
|---|---|---|
| 인터페이스 | app/browser/driver.py | `BrowserDriver` Protocol(`run`, `pay`), `BrowserStep`, `BrowserUnavailable` |
| 가짜 | app/browser/fake.py | 접속 없이 open→read→click→(payment 또는 done). "결제/주문/구매/예약금"이 목표에 있으면 12,000원 결제 단계로 멈춤 |
| 실제(자리) | app/browser/playwright_driver.py | 미설치면 `BrowserUnavailable`, 구현은 이후 과제 |
| 팩토리 | app/browser/factory.py | `BROWSER_DRIVER=playwright`+설치됨이면 실제, 아니면 가짜 폴백 |
| 도구 | tools/builtin.py `register_browser_tools` | `browser_task`, `browser_pay`(승인 필요) |
| 이벤트 | schemas/events.py `BrowserProgress` | SSE 8번째 이벤트 `browser_progress`. DB에는 저장 안 함 |
| 루프 | agent/loop.py, services/chat_service.py | `ToolOutput.events`를 ToolResult 직전에 흘려보냄(id는 루프가 채움). 승인 후 실행에서도 동일 |
| FE | types/events.ts, hooks/useChatStream.ts | 이벤트를 받아 실행 중인 도구 카드 한 줄을 "N단계 · 설명"으로 갱신 |
| 테스트 | tests/test_browser.py | 4개 × (메모리, Postgres) + 폴백 1개 |

## 결정 기록
- **결제는 도구를 둘로 분리**(`browser_task`는 조회·탐색, `browser_pay`는 결제 전용+승인 필수). 새 승인 장치를 만들지 않고 F6를 그대로 재사용. 드라이버가 결제 단계를 만나면 스스로 누르지 않고 멈춘다.
- **진행 이벤트는 도구가 끝난 뒤 한꺼번에 흘려보냄(1차).** 도구 실행 중 실시간 스트리밍은 도구에 이벤트 큐를 넘기는 구조 변경이 필요해서 이후 과제. 이벤트 모양(`id, step, kind, description, url, screenshot`)은 그대로 쓰면 된다.
- **스크린샷은 필드만 확보**(`screenshot` data URL, 가짜는 None). FE 이미지 표시, 저장 정책(용량·민감정보)은 이후 과제. 저장하지 않는 일회성 이벤트라 새로고침하면 사라짐.
- **로그인은 이번 범위 밖.** 비밀번호를 채팅에 쓰지 않는다는 원칙만 도구 설명에 넣었다. 보안 폼(서버만 값을 보관하는 입력창)은 Playwright 구현과 함께 설계 필요.
- **SSRF**: 실제 드라이버일 때만 `start_url`에 사설망 차단(web_fetch와 같은 검사). 가짜는 접속을 안 하므로 생략(테스트가 DNS 없이 돌게).
- 단계 최대 30개로 제한(무한 루프 방지). 예약 작업·패널 갱신에서 승인 필요 도구는 이미 막혀 있어 결제는 자동 실행되지 않는다.

## Playwright 선택 설치 (PC에서)
```
cd apps/api
uv add --optional browser playwright     # pyproject에 extras 추가
uv sync --extra browser
uv run playwright install chromium
# .env
BROWSER_DRIVER=playwright
```
아직 `PlaywrightBrowserDriver.run/pay`는 구현 전이라 켜도 "구현 전" 안내가 나온다. 다음 구현 때 할 일: 페이지 컨텍스트 1개, LLM이 스크린샷+DOM 요약을 보고 다음 행동 고르기, 단계마다 `BrowserStep`, 결제 버튼 직전 payment 단계.

## 프론트엔드 비유
- `BrowserDriver` = 테스트에서 갈아 끼우는 API 클라이언트 인터페이스 (실제=Playwright, 테스트=Fake). Playwright 자체가 E2E 테스트 도구이니 "AI가 대신 돌리는 Playwright 스크립트"에 가깝다.
- `browser_progress` = 업로드 진행률 이벤트(onprogress). 결제 승인 = 위험한 버튼에 거는 `confirm()` 모달.

## 검증
- pytest 138 통과 (메모리 69 + Postgres 69, 브라우저 테스트 9). DB 변경 없음(Alembic 0007 그대로).
- pnpm build 통과, gen-types 재생성. 실제 브라우저·실제 사이트는 시험하지 않음.
