from typing import TypedDict

from app.models.goal import GoalAnalysis
from app.models.plan import GoalPlan
from app.models.task import TaskItem

"""
State passed between LangGraph nodes. Each node returns a partial dict that
is merged into this state. Persisted per thread_id by the Postgres checkpointer.
"""


class LifeInboxState(TypedDict, total=False):
    user_input: str
    goal_analysis: GoalAnalysis
    deadline_resolution: dict | None
    deadline_confirmed: bool | None
    confirmation_response: str | None
    research_results: list[dict]
    plan: GoalPlan
    scheduling_status: str
    scheduling_message: str | None
    task_item: TaskItem | None
    # --- added for plan review / retries ---
    plan_source: str | None          # "ai" | "user" (who produced current plan)
    plan_decision: str | None        # approved | regenerate | edited | invalid_edit
    plan_feedback: str | None        # user's regeneration feedback
    generation_attempts: int         # automatic regenerations after schedule failure
