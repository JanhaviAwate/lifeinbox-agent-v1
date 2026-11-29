import uuid
from typing import Any

from pydantic import BaseModel, Field


class RunCreate(BaseModel):
    message: str = Field(min_length=3, max_length=2000)


class RunResume(BaseModel):
    """Resume payload.

    deadline_confirmation: {"confirmed": bool, "deadline": "YYYY-MM-DD" | null}
    plan_review: {"decision": "approve" | "edit" | "regenerate",
                  "feedback": str | null, "plan": {...GoalPlan...} | null}
    """

    value: dict[str, Any]


class RunResponse(BaseModel):
    run_id: uuid.UUID
    status: str
    interrupt: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    message: str | None = None
