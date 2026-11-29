import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.db_models import Goal, Task, User
from app.schemas.goal import GoalDetail, GoalOut, GoalUpdate
from app.security import get_current_user

router = APIRouter(prefix="/api/goals", tags=["goals"])


def goals_with_progress(db: Session, user_id: uuid.UUID, goals: list[Goal]) -> list[GoalOut]:
    rows = db.execute(
        select(
            Task.goal_id,
            func.count(Task.id),
            func.count(Task.id).filter(Task.status == "completed"),
        )
        .where(Task.user_id == user_id, Task.goal_id.is_not(None))
        .group_by(Task.goal_id)
    ).all()
    counts = {goal_id: (total, done) for goal_id, total, done in rows}

    result = []
    for goal in goals:
        out = GoalOut.model_validate(goal)
        out.total_tasks, out.completed_tasks = counts.get(goal.id, (0, 0))
        result.append(out)
    return result


def _owned_goal(db: Session, user: User, goal_id: uuid.UUID) -> Goal:
    goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.user_id == user.id))
    if goal is None:
        raise HTTPException(404, "Goal not found")
    return goal


@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    goals = db.scalars(
        select(Goal).where(Goal.user_id == user.id).order_by(Goal.created_at.desc())
    ).all()
    return goals_with_progress(db, user.id, list(goals))


@router.get("/{goal_id}", response_model=GoalDetail)
def get_goal(
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = db.scalar(
        select(Goal)
        .where(Goal.id == goal_id, Goal.user_id == user.id)
        .options(selectinload(Goal.tasks), selectinload(Goal.plans))
    )
    if goal is None:
        raise HTTPException(404, "Goal not found")

    base = goals_with_progress(db, user.id, [goal])[0]
    detail = GoalDetail.model_validate(goal)
    detail.total_tasks, detail.completed_tasks = base.total_tasks, base.completed_tasks
    return detail


@router.patch("/{goal_id}", response_model=GoalOut)
def update_goal(
    goal_id: uuid.UUID,
    body: GoalUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    goal = _owned_goal(db, user, goal_id)

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)
    return goals_with_progress(db, user.id, [goal])[0]


@router.delete("/{goal_id}", status_code=204)
def delete_goal(
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    db.delete(_owned_goal(db, user, goal_id))
    db.commit()
