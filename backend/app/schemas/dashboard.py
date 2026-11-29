from pydantic import BaseModel

from app.schemas.goal import GoalOut
from app.schemas.task import TaskOut


class DashboardOut(BaseModel):
    total_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    overdue_tasks: int
    active_goals: list[GoalOut]
    upcoming_tasks: list[TaskOut]
    overdue: list[TaskOut]
