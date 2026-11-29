import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_models import Goal, Task, User
from app.schemas.task import TaskCreate, TaskOut, TaskStatus, TaskUpdate
from app.security import get_current_user

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _owned_task(db: Session, user: User, task_id: uuid.UUID) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


def _check_goal(db: Session, user: User, goal_id: uuid.UUID | None):
    if goal_id is None:
        return
    goal = db.scalar(select(Goal).where(Goal.id == goal_id, Goal.user_id == user.id))
    if goal is None:
        raise HTTPException(404, "Goal not found")


@router.get("", response_model=list[TaskOut])
def list_tasks(
    status: TaskStatus | None = None,
    goal_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Task).where(Task.user_id == user.id)

    if status:
        query = query.where(Task.status == status)
    if goal_id:
        query = query.where(Task.goal_id == goal_id)

    query = query.order_by(
        Task.deadline.is_(None), Task.deadline, Task.position, Task.created_at
    )
    return db.scalars(query).all()


@router.post("", response_model=TaskOut, status_code=201)
def create_task(
    body: TaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _check_goal(db, user, body.goal_id)

    task = Task(user_id=user.id, source="manual", **body.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID,
    body: TaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = _owned_task(db, user, task_id)
    changes = body.model_dump(exclude_unset=True)

    if "goal_id" in changes:
        _check_goal(db, user, changes["goal_id"])

    for field, value in changes.items():
        setattr(task, field, value)

    if "status" in changes:
        task.completed_at = (
            datetime.now(timezone.utc) if changes["status"] == "completed" else None
        )

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    db.delete(_owned_task(db, user, task_id))
    db.commit()
