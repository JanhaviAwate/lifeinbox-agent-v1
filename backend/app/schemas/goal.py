import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.task import TaskOut


class GoalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    goal_type: str
    deadline: date | None
    status: str
    created_at: datetime
    total_tasks: int = 0
    completed_tasks: int = 0


class PlanSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    summary: str
    deadline: date | None
    created_at: datetime


class GoalDetail(GoalOut):
    original_input: str | None = None
    plans: list[PlanSummaryOut] = []
    tasks: list[TaskOut] = []


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    deadline: date | None = None
    status: Literal["active", "completed", "archived"] | None = None
