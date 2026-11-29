# LifeInbox

**An AI-powered goal and task planner.** Describe a goal in plain language, such as *"I want to prepare for an AI Engineer interview in the next 7 days"*, and LifeInbox turns it into a researched, scheduled, editable plan that you approve before anything is saved.

<img width="2855" height="1632" alt="image" src="https://github.com/user-attachments/assets/99b6d0cc-5709-4ca2-a0f8-74f1d54a24b8" />
<img width="2918" height="1039" alt="image" src="https://github.com/user-attachments/assets/316879fe-e8e8-449b-af04-99e431eb002d" />
<img width="2848" height="1635" alt="image" src="https://github.com/user-attachments/assets/17552e0e-b2ee-48de-8928-306257521107" />
<img width="2899" height="1670" alt="Screenshot 2026-11-29 224646" src="https://github.com/user-attachments/assets/dba04bde-bf57-43a3-9ece-c164d393da63" />


## What it does

1. **Understands your goal:** an LLM extracts the goal, its type, your intent (single task, full plan, or research) and any deadline phrase.
2. **Interprets the deadline:** phrases like "in 7 days" or "this weekend" become real dates, and the app asks you to confirm them (human-in-the-loop). You can correct the date.
3. **Researches:** it searches the web (Tavily) for relevant guides and documentation when needed.
4. **Generates a plan:** it builds structured tasks with durations, dependencies and resource links. Links are checked against the search results, so none are invented.
5. **Schedules it:** tasks are placed in dependency order within a daily time budget and before the deadline.
6. **Lets you review:** edit tasks, regenerate with feedback, or approve. Only approved plans are stored.
7. **Tracks progress:** a dashboard shows goals, progress, overdue tasks and the next 7 days. You can also create and manage tasks manually, without the AI.

Each user has their own account, and all data is private to that user.

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| AI workflow | LangGraph, LangChain, Tavily search |
| LLM providers | Groq, Gemini and OpenAI, with automatic fallback |
| Database | PostgreSQL, SQLAlchemy 2.x, Psycopg, Alembic |
| Auth | JWT (PyJWT) and bcrypt password hashing |
| Frontend | React, Vite, JavaScript, React Router, plain CSS |
| Tooling | uv, Docker Compose |

---

## How the AI workflow works

```
goal_analyzer → date_resolver → deadline_confirmation ⏸ (you confirm)
                                          │
                     ┌────────────────────┼─────────────────┐
                create_task          create_plan          end
                     │                    │
               task_creation          research
                                          │
                                    plan_generator ◄──────────────┐
                                          │                       │
                                    plan_scheduler ── fails ──────┤ (auto-retry)
                                          │                       │
                                      plan_review ⏸ ── regenerate ┘
                                          │   └── edit → reschedule
                                       approve
                                          │
                              saved to PostgreSQL
```

- The graph **pauses** at two points, deadline confirmation and plan review. Its state is stored in PostgreSQL by LangGraph's checkpointer, so a paused run survives a server restart.
- The scheduler handles dependencies, a daily capacity limit and the deadline, and rejects plans that cannot fit.
- If scheduling fails, the plan is regenerated automatically up to twice. Plans you have edited are never overwritten.

---

## Project structure

```
lifeinbox/
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, routers, startup
│   │   ├── config.py            # settings from .env
│   │   ├── security.py          # password hashing, JWT, current user
│   │   ├── database.py          # SQLAlchemy engine and session
│   │   ├── api/routes/          # auth, goals, plans, tasks, dashboard, agent
│   │   ├── schemas/             # request/response models
│   │   ├── db_models/           # SQLAlchemy tables
│   │   ├── models/              # Pydantic models used by the AI workflow
│   │   ├── graph/               # LangGraph workflow and state
│   │   └── services/            # LLM factory, goal analyzer, date resolver,
│   │                            # research, scheduler, persistence
│   ├── migrations/              # Alembic migrations
│   └── .env.example
└── frontend/
    └── src/
        ├── pages/               # Dashboard, NewGoal, Tasks, GoalDetail, Auth
        ├── components/
        ├── api.js               # API client
        └── auth.jsx             # auth context
```

---

## Setup

### Prerequisites
- [Docker](https://www.docker.com/) (for PostgreSQL)
- [uv](https://docs.astral.sh/uv/) and Python 3.12
- Node.js 18 or later
- At least one LLM API key (Groq, Google Gemini or OpenAI) and a [Tavily](https://tavily.com/) API key

### 1. Clone
```bash
git clone https://github.com/<your-username>/lifeinbox.git
cd lifeinbox
```

### 2. Start PostgreSQL
```bash
docker compose up -d
```
The database runs on `localhost:5433` (user, password and database are all `lifeinbox`).

### 3. Configure the backend
```bash
cd backend
cp .env.example .env        # on Windows: copy .env.example .env
```
Open `.env` and set:
- `SECRET_KEY`: generate one with
  `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"`
- At least one of `GROQ_API_KEY`, `GOOGLE_API_KEY` or `OPENAI_API_KEY`
- `TAVILY_API_KEY`
- `DATABASE_URL` should stay `postgresql+psycopg://lifeinbox:lifeinbox@localhost:5433/lifeinbox`

### 4. Install dependencies and create the tables
```bash
uv sync
uv run alembic upgrade head
```

### 5. Run the backend
```bash
uv run python -m uvicorn app.main:app --reload --port 8000
```
API docs are at http://127.0.0.1:8000/docs.

### 6. Run the frontend
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173, create an account, and click **New goal**.

---

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Tasks | `GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/{id}` |
| Goals | `GET /api/goals`, `GET/PATCH/DELETE /api/goals/{id}` |
| Plans | `GET /api/plans`, `GET /api/plans/{id}` |
| Dashboard | `GET /api/dashboard` |
| AI agent | `POST /api/agent/runs`, `POST /api/agent/runs/{id}/resume`, `GET /api/agent/runs/{id}` |

All endpoints except register and login require a `Bearer` token, and every query is filtered by the logged-in user.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ECONNREFUSED 127.0.0.1:8000` in the frontend | The backend isn't running. Start it (step 5). |
| `password authentication failed for user "lifeinbox"` | Another PostgreSQL is using the port, or an old volume has a different password. Use port `5433` as above, or run `docker compose down -v` and start again (this deletes the data). |
| `relation "users" does not exist` | Run `uv run alembic upgrade head`. |
| `SECRET_KEY is missing` | Create `backend/.env` and run the backend from the `backend/` folder. |
| `No module named 'app'` | Run uvicorn from the `backend/` folder, using `uv run`. |
| 502 "AI workflow failed" | Check the backend terminal for the real error, often an invalid or rate-limited LLM key. |

---

## Known limitations

- No rate limiting, email verification or password reset yet.
- The login token is kept in `localStorage`. This is fine for a portfolio project, but production apps should use httpOnly cookies.
- LLM output is validated but can still occasionally need a **Regenerate**.
- No automated tests yet.

## Ideas for next steps

- Calendar export (ICS) and reminders
- Drag-and-drop task reordering
- Per-user working hours instead of a fixed daily capacity
- Automated tests and CI
- Deployment (frontend on Vercel, backend and database on Render or Railway)

---

## License

Add a license of your choice, for example MIT.
