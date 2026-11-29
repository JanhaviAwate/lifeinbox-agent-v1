
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class TaskItem(BaseModel):
    task_id: str = Field(
        description="Unique ID for the task"
    )

    title: str = Field(
        description="Short title of the task"
    )

    description: str = Field(
        default="",
        description="Additional details about the task"
    )

    deadline: date | None = Field(
        default=None,
        description="Due date for the task"
    )

    status: Literal[
        "pending",
        "in_progress",
        "completed"
    ] = "pending"
