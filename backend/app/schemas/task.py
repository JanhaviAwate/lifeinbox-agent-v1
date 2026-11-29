import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TaskStatus = Literal["pending", "in_progress", "completed"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = ""
    deadline: date | None = None
    estimated_minutes: int | None = Field(default=None, gt=0)
    goal_id: uuid.UUID | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    status: TaskStatus | None = None
    deadline: date | None = None
    estimated_minutes: int | None = Field(default=None, gt=0)
    goal_id: uuid.UUID | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    goal_id: uuid.UUID | None
    plan_id: uuid.UUID | None
    title: str
    description: str
    status: TaskStatus
    source: str
    deadline: date | None
    estimated_minutes: int | None
    scheduled_start: date | None
    scheduled_end: date | None
    depends_on: list[str]
    resource_urls: list[str]
    position: int
    created_at: datetime
    completed_at: datetime | None
