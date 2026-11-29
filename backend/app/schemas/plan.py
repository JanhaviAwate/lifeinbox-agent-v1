import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.task import TaskOut


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    goal_id: uuid.UUID
    summary: str
    deadline: date | None
    status: str
    created_at: datetime


class PlanDetail(PlanOut):
    tasks: list[TaskOut] = []
