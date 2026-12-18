# 2단계 완료 기록 (V1) — F2·F6·F8·F9·F1-05 구현, F7 설계

2026-12-18 오토파일럿. 브랜치 `feat/stage2`, draft PR #2.

## 1. 한눈에 (프론트 비유)

| 기능 | BE 구성 | 프론트로 치면 | Alembic |
|---|---|---|---|
| F2 프로젝트 | projects 테이블, 대화 1:1, instructions | 폴더별 채팅 탭 + 폴더 설정값 | 0002 |
| F6 승인 카드 | approvals, SSE `approval_request`, `POST /api/approvals/{id}` | 결제 직전 confirm 모달 (상태는 서버가 보관) | 0003 |
| F8 예약 작업 | scheduled_tasks·task_runs, asyncio 스케줄러(20초 tick) | setInterval + 실행 로그 | 0004 |
| F9 스킬 | skills, 임베딩 유사도 상위 2개 프롬프트 주입 | 자동완성되는 snippet 모음 | 0005 |
| F1-05 긴 대화 요약 | `agent/summary.py` | 가상 스크롤: 위쪽은 접고 최근만 렌더 | 없음 |

## 2. F1-05 긴 대화 요약

```
DB 최근 200개 → _to_llm → compress_history(예산 12,000자)
   예산 이하  → 그대로
   예산 초과  → 최근 것부터 예산만큼 원문 유지(최소 4개, user로 시작)
               나머지 → "- 사용자: 앞 80자…" 줄 요약(최대 1,500자)
                       → 시스템 프롬프트 "대화 앞부분 요약"에 붙임
```
결정: 규칙 기반 요약(LLM 호출 없음 → 비용·지연 0, 테스트 쉬움). 토큰은 글자 수로 근사(`HISTORY_CHAR_BUDGET`). 정확도가 아쉬우면 LLM 요약으로 교체(같은 함수 시그니처).

## 3. F7 계정 연동 설계 (구현 안 함: OAuth 클라이언트 시크릿은 사용자만 줄 수 있음)

```
FE /settings/connections ──GET /api/connections──▶ 연결 목록(provider, 상태)
      │ "Google 연결" ──▶ GET /api/connections/google/authorize ──302──▶ Google 동의 화면
      ◀── /api/connections/google/callback?code&state ── 토큰 교환 ── connections 테이블(암호화 저장)
에이전트 도구: gmail_search, calendar_list (읽기=자동), gmail_send, calendar_create (쓰기=F6 승인 카드 필수)
```
| 항목 | 설계 |
|---|---|
| 테이블 connections | id, provider, account_email, scopes, access_token_enc, refresh_token_enc, expires_at, status |
| 암호화 | Fernet, 키는 `.env`의 `TOKEN_ENCRYPTION_KEY` |
| 환경변수(.env.example에 추가 예정) | GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, OAUTH_REDIRECT_BASE |
| 보안 | state는 서버 서명 쿠키로 CSRF 방지, 최소 scope, 해제 시 토큰 폐기 |
| 키 없을 때 | FakeConnector가 가짜 메일·일정을 돌려줌 (UI 개발 가능) |
| 사용자 할 일 | Google Cloud에서 OAuth 클라이언트 생성 후 `.env`에 입력 |

## 4. 사용자가 PC에서 할 일
1. `apps/api/.env`에 실제 LLM/임베딩/Tavily 키 입력 후 동작 확인
2. `uv run alembic upgrade head` (0002~0005 적용)
3. draft PR #2 검토 후 직접 머지
