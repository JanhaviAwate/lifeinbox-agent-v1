
from datetime import date, timedelta

from app.models.plan import GoalPlan, PlanTask


class PlanValidationError(Exception):
    """Raised when a generated plan is invalid or unschedulable."""


def validate_plan(plan: GoalPlan) -> None:
    tasks = plan.tasks

    if not tasks:
        raise PlanValidationError("The plan contains no tasks.")

    task_ids = [task.task_id for task in tasks]

    if len(task_ids) != len(set(task_ids)):
        raise PlanValidationError("Task IDs must be unique.")

    known_ids = set(task_ids)

    for task in tasks:
        if not task.task_id.strip():
            raise PlanValidationError("Task ID cannot be empty.")

        if not task.title.strip():
            raise PlanValidationError(
                f"Task {task.task_id} has an empty title."
            )

        if task.estimated_minutes <= 0:
            raise PlanValidationError(
                f"Task {task.task_id} must have a positive duration."
            )

        for dependency in task.depends_on:
            if dependency not in known_ids:
                raise PlanValidationError(
                    f"Task {task.task_id} depends on unknown task "
                    f"{dependency}."
                )

        if task.task_id in task.depends_on:
            raise PlanValidationError(
                f"Task {task.task_id} cannot depend on itself."
            )


def topological_sort(plan: GoalPlan) -> list[PlanTask]:
    """
    Return tasks in dependency order.
    Raises an error if the dependency graph contains a cycle.
    """

    task_map = {
        task.task_id: task
        for task in plan.tasks
    }

    visited = set()
    visiting = set()
    ordered_tasks = []

    def visit(task_id: str):
        if task_id in visiting:
            raise PlanValidationError(
                "Circular task dependencies detected."
            )

        if task_id in visited:
            return

        visiting.add(task_id)

        task = task_map[task_id]

        for dependency in task.depends_on:
            visit(dependency)

        visiting.remove(task_id)
        visited.add(task_id)
        ordered_tasks.append(task)

    for task in plan.tasks:
        visit(task.task_id)

    return ordered_tasks


def schedule_plan(
    plan: GoalPlan,
    deadline: date,
    start_date: date,
    daily_capacity_minutes: int = 180,
) -> GoalPlan:
    """
    Schedule tasks in dependency order.

    Tasks can span multiple days.
    Independent tasks can share a day.
    Dependent tasks start on the day after their
    dependencies finish.
    """

    if daily_capacity_minutes <= 0:
        raise PlanValidationError(
            "Daily capacity must be greater than zero."
        )

    if start_date > deadline:
        raise PlanValidationError(
            "The start date is after the deadline."
        )

    validate_plan(plan)

    ordered_tasks = topological_sort(plan)

    scheduled_tasks = []
    task_end_dates = {}

    current_day = start_date
    remaining_minutes = daily_capacity_minutes

    for task in ordered_tasks:

        # Dependencies must finish before this task starts.
        if task.depends_on:
            dependency_end = max(
                task_end_dates[dependency]
                for dependency in task.depends_on
            )

            earliest_start = dependency_end + timedelta(days=1)

            if current_day < earliest_start:
                current_day = earliest_start
                remaining_minutes = daily_capacity_minutes

        # Roll over BEFORE recording the start date if the previous task
        # consumed the whole day (otherwise the start date is stale).
        if remaining_minutes == 0:
            current_day += timedelta(days=1)
            remaining_minutes = daily_capacity_minutes

        task_start = current_day
        minutes_remaining = task.estimated_minutes

        while minutes_remaining > 0:

            if remaining_minutes == 0:
                current_day += timedelta(days=1)
                remaining_minutes = daily_capacity_minutes

            allocated = min(
                minutes_remaining,
                remaining_minutes,
            )

            minutes_remaining -= allocated
            remaining_minutes -= allocated

        task_end = current_day

        if task_end > deadline:
            raise PlanValidationError(
                f"Task '{task.title}' cannot fit before "
                f"the deadline {deadline}."
            )

        scheduled_task = task.model_copy(
            update={
                "scheduled_start": task_start,
                "scheduled_end": task_end,
            }
        )

        scheduled_tasks.append(scheduled_task)
        task_end_dates[task.task_id] = task_end

    return plan.model_copy(
        update={
            "deadline": deadline,
            "tasks": scheduled_tasks,
        }
    )
