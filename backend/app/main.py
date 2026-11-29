from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import agent, auth, dashboard, goals, plans, tasks
from app.config import CORS_ORIGINS
from app.graph.lifeinbox_graph import close_graph, get_graph


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_graph()  # opens the checkpointer pool and creates its tables
    yield
    close_graph()


app = FastAPI(
    title="LifeInbox API",
    description="AI-powered personal goal and task planner",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, goals, plans, tasks, dashboard, agent):
    app.include_router(module.router)


@app.get("/")
def root():
    return {"message": "Welcome to LifeInbox API"}


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "application": "LifeInbox"}
