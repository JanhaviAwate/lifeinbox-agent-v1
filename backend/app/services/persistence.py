import uuid

from sqlalchemy.orm import Session

from app.db_models import Goal, Plan, Task
from app.models.goal import GoalAnalysis
from app.models.plan import GoalPlan
from app.models.task import TaskItem


def save_approved_plan(
    db: Session,
    user_id: uuid.UUID,
    goal_analysis: GoalAnalysis,
    plan: GoalPlan,
    original_input: str,
) -> Plan:
    """Persist an approved plan as Goal + Plan + Tasks in one transaction."""
    try:
        goal = Goal(
            user_id=user_id,
            title=goal_analysis.goal,
            goal_type=goal_analysis.goal_type,
            original_input=original_input,
            deadline=plan.deadline,
        )
        db.add(goal)
        db.flush()

        plan_row = Plan(
            user_id=user_id,
            goal_id=goal.id,
            summary=plan.summary,
            deadline=plan.deadline,
        )
        db.add(plan_row)
        db.flush()

        # LLM task_ids (task_1, ...) are only unique within one plan,
        # so every task gets a real UUID and depends_on is remapped.
        id_map = {t.task_id: uuid.uuid4() for t in plan.tasks}

        for position, t in enumerate(plan.tasks):
            db.add(
                Task(
                    id=id_map[t.task_id],
                    user_id=user_id,
                    goal_id=goal.id,
                    plan_id=plan_row.id,
                    client_task_id=t.task_id,
                    title=t.title,
                    description=t.description,
                    estimated_minutes=t.estimated_minutes,
                    scheduled_start=t.scheduled_start,
                    scheduled_end=t.scheduled_end,
                    deadline=t.scheduled_end or plan.deadline,
                    depends_on=[
                        str(id_map[d]) for d in t.depends_on if d in id_map
                    ],
                    resource_urls=list(t.resource_urls),
                    source="ai",
                    position=position,
                )
            )

        db.commit()
        db.refresh(plan_row)
        return plan_row
    except Exception:
        db.rollback()
        raise


def save_task_item(db: Session, user_id: uuid.UUID, item: TaskItem) -> Task:
    """Persist a single standalone task produced by the create_task intent."""
    try:
        task = Task(
            user_id=user_id,
            title=item.title,
            description=item.description,
            deadline=item.deadline,
            status=item.status,
            source="ai",
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task
    except Exception:
        db.rollback()
        raise
