from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.routes.goals import goals_with_progress
from app.database import get_db
from app.db_models import Goal, Task, User
from app.schemas.dashboard import DashboardOut
from app.security import get_current_user
from app.services.date_resolver import get_local_now

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from datetime import timedelta

    today = get_local_now().date()

    counts = dict(
        db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.user_id == user.id)
            .group_by(Task.status)
        ).all()
    )

    open_tasks = Task.user_id == user.id, Task.status != "completed"

    overdue = db.scalars(
        select(Task)
        .where(*open_tasks, Task.deadline < today)
        .order_by(Task.deadline)
        .limit(20)
    ).all()

    upcoming = db.scalars(
        select(Task)
        .where(*open_tasks, Task.deadline >= today, Task.deadline <= today + timedelta(days=7))
        .order_by(Task.deadline, Task.position)
        .limit(20)
    ).all()

    goals = db.scalars(
        select(Goal)
        .where(Goal.user_id == user.id, Goal.status == "active")
        .order_by(Goal.created_at.desc())
    ).all()

    return DashboardOut(
        total_tasks=sum(counts.values()),
        pending_tasks=counts.get("pending", 0),
        in_progress_tasks=counts.get("in_progress", 0),
        completed_tasks=counts.get("completed", 0),
        overdue_tasks=len(overdue),
        active_goals=goals_with_progress(db, user.id, list(goals)),
        upcoming_tasks=upcoming,
        overdue=overdue,
    )
