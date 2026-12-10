# 개발 프롬프트 v1 (2026-12-10) — 폐기
- 구조: Next.js가 FE + BE(API Route) 모두 담당, Vercel AI SDK, Supabase(Postgres+pgvector), Inngest/Trigger.dev, Playwright(3단계).
- 단계: MVP(채팅+검색/메모리) → 2단계(Google 연동, 승인 카드, 예약 작업) → 3단계(브라우저 에이전트, 결제 승인).
- 폐기 사유: 에이전트 루프/백그라운드 작업/브라우저 자동화를 위해 BE 분리 필요 → v2(FastAPI)로 교체.
