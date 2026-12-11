.PHONY: db db-down migrate api web test test-db gen-types

TEST_DATABASE_URL ?= postgresql+asyncpg://myagent:myagent@localhost:5432/myagent_test

db:         ## Postgres + pgvector 켜기
	docker compose up -d db

db-down:
	docker compose down

migrate:    ## 개발 DB + 테스트 DB에 마이그레이션
	cd apps/api && uv run alembic upgrade head
	cd apps/api && DATABASE_URL=$(TEST_DATABASE_URL) uv run alembic upgrade head

api:        ## FastAPI :8000 (/docs)
	cd apps/api && uv run fastapi dev app/main.py

web:        ## Next.js :3000
	cd apps/web && pnpm dev

test:       ## 백엔드 테스트 (메모리 저장소만)
	cd apps/api && uv run pytest -q

test-db:    ## 백엔드 테스트 (메모리 + Postgres)
	cd apps/api && TEST_DATABASE_URL=$(TEST_DATABASE_URL) uv run pytest -q

gen-types:  ## OpenAPI → TS 타입 (api 서버가 켜져 있어야 함)
	cd apps/web && pnpm dlx openapi-typescript http://localhost:8000/openapi.json -o types/api.gen.ts
