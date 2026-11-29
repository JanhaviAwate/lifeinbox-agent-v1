import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException
from langgraph.types import Command
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_models import AgentRun, User
from app.graph.lifeinbox_graph import get_graph
from app.schemas.agent import RunCreate, RunResponse, RunResume
from app.schemas.task import TaskOut
from app.security import get_current_user
from app.services import persistence

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agent", tags=["agent"])

ACTIVE_STATUSES = {"awaiting_deadline", "awaiting_plan_review"}


def _config(run: AgentRun) -> dict:
    return {"configurable": {"thread_id": str(run.id)}}


def _owned_run(db: Session, user: User, run_id: uuid.UUID) -> AgentRun:
    run = db.get(AgentRun, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(404, "Run not found")
    return run


def _build_response(run: AgentRun, db: Session) -> RunResponse:
    """Inspect the checkpoint after an invoke: paused (interrupt) or finished."""
    graph = get_graph()
    snapshot = graph.get_state(_config(run))
    pending = [i.value for task in snapshot.tasks for i in task.interrupts]

    if pending:
        payload = pending[0]
        run.status = (
            "awaiting_deadline"
            if payload.get("type") == "deadline_confirmation"
            else "awaiting_plan_review"
        )
        db.commit()
        return RunResponse(run_id=run.id, status=run.status, interrupt=payload)

    values = snapshot.values

    if values.get("plan_decision") == "approved" and values.get("plan"):
        plan_row = persistence.save_approved_plan(
            db, run.user_id, values["goal_analysis"], values["plan"], run.user_input
        )
        run.status = "completed"
        db.commit()
        return RunResponse(
            run_id=run.id,
            status="completed",
            result={
                "type": "plan",
                "plan_id": str(plan_row.id),
                "goal_id": str(plan_row.goal_id),
            },
        )

    if values.get("task_item"):
        task = persistence.save_task_item(db, run.user_id, values["task_item"])
        run.status = "completed"
        db.commit()
        return RunResponse(
            run_id=run.id,
            status="completed",
            result={"type": "task", "task": TaskOut.model_validate(task).model_dump(mode="json")},
        )

    if values.get("research_results") and "create_plan" not in values["goal_analysis"].intents:
        run.status = "completed"
        db.commit()
        return RunResponse(
            run_id=run.id,
            status="completed",
            result={"type": "research", "results": values["research_results"]},
        )

    run.status = "ended"
    db.commit()
    message = (
        "The deadline was not confirmed, so nothing was created."
        if not values.get("deadline_confirmed")
        else "Nothing was created for this request."
    )
    return RunResponse(run_id=run.id, status="ended", message=message)


def _invoke(run: AgentRun, db: Session, payload):
    try:
        get_graph().invoke(payload, _config(run))
    except Exception:
        logger.exception("Agent run %s failed", run.id)
        run.status = "failed"
        db.commit()
        raise HTTPException(502, "The AI workflow failed. Please try again.")


@router.post("/runs", response_model=RunResponse, status_code=201)
def start_run(
    body: RunCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    run = AgentRun(user_id=user.id, user_input=body.message, status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    _invoke(run, db, {"user_input": body.message})
    return _build_response(run, db)


@router.post("/runs/{run_id}/resume", response_model=RunResponse)
def resume_run(
    run_id: uuid.UUID,
    body: RunResume,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    run = _owned_run(db, user, run_id)

    if run.status not in ACTIVE_STATUSES:
        raise HTTPException(409, f"Run is not waiting for input (status: {run.status})")

    _invoke(run, db, Command(resume=body.value))
    return _build_response(run, db)


@router.get("/runs/{run_id}", response_model=RunResponse)
def get_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Lets the frontend recover a paused run after a page refresh."""
    run = _owned_run(db, user, run_id)

    if run.status not in ACTIVE_STATUSES:
        return RunResponse(run_id=run.id, status=run.status)

    return _build_response(run, db)
