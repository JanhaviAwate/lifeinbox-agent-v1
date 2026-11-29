# LifeInbox: integration pack (multi-user backend + new React frontend)

This pack contains ONLY new or changed files. Your unchanged files (`app/models/*`,
`goal_analyzer.py`, `date_resolver.py`, `database.py`) are copied in for convenience
so the tree is complete; they are byte-identical to what you uploaded.

## What changed vs. your upload
| File | Change |
|---|---|
| `services/plan_scheduler.py` | Fixed stale start date when previous task fills the day |
| `services/llm_factory.py` | `get_available_models()` cached with `lru_cache` |
| `services/research_service.py` | Query capped at 380 chars; failures degrade to `[]` |
| `graph/lifeinbox_graph.py` | Postgres checkpointer, plan-review interrupt, regenerate/edit loop, auto-retry on schedule failure, URL allow-list, intent routing fix |
| `graph/lifeinbox_state.py` | Added `plan_source`, `plan_decision`, `plan_feedback`, `generation_attempts` |
| `main.py` | Routers, lifespan, env-driven CORS |

New: `config.py`, `security.py` (bcrypt + JWT), `db_models/*`, `schemas/*`,
`api/routes/*`, `services/persistence.py`, `alembic/env.py`, `docker-compose.yml`, `frontend/*`.

## Setup (Windows, uv)
```powershell
docker compose up -d                      # Postgres on :5432

cd backend
copy .env.example .env                    # then fill in SECRET_KEY + API keys
uv add pyjwt bcrypt langgraph-checkpoint-postgres "psycopg[binary,pool]" alembic

uv run alembic init -t generic alembic_tmp   # only if you don't have alembic/ yet;
                                             # then keep alembic.ini, replace alembic/env.py with the one here
uv run alembic revision --autogenerate -m "initial schema"
uv run alembic upgrade head

uv run uvicorn app.main:app --reload --port 8000
```
In `alembic.ini` leave `sqlalchemy.url` blank; `env.py` reads `DATABASE_URL`.

```powershell
cd frontend
npm install
npm run dev                               # http://localhost:5173 (proxies /api -> :8000)
```

## API
`POST /api/auth/register|login`, `GET /api/auth/me`
`GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/{id}`
`GET /api/goals`, `GET/PATCH/DELETE /api/goals/{id}`, `GET /api/plans`, `GET /api/plans/{id}`
`GET /api/dashboard`
`POST /api/agent/runs` -> `POST /api/agent/runs/{id}/resume` (deadline_confirmation, then plan_review) -> persisted on approve.
Every query is filtered by the authenticated `user_id`.

## Known limitations
- No rate limiting / email verification / password reset.
- JWT lives in localStorage (fine for a portfolio app; use httpOnly cookies for production).
- `date_resolver`: "this weekend" asked on a Sunday resolves to *next* weekend (unchanged).
