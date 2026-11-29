import logging
import os
from datetime import date, timedelta

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import ValidationError

from app.graph.lifeinbox_state import LifeInboxState
from app.models.plan import GoalPlan
from app.models.task import TaskItem
from app.services.date_resolver import get_local_now, resolve_date_phrase
from app.services.goal_analyzer import analyze_goal
from app.services.llm_factory import get_structured_llm
from app.services.plan_scheduler import PlanValidationError, schedule_plan
from app.services.research_service import research_goal

logger = logging.getLogger(__name__)

DAILY_CAPACITY_MINUTES = 180
MAX_AUTO_RETRIES = 2  # automatic regenerations when scheduling fails


# ---------------------------------------------------------------- nodes ----
def goal_analyzer_node(state: LifeInboxState):
    goal_analysis = analyze_goal(state["user_input"])
    logger.info("Goal analysis: %s", goal_analysis)
    return {"goal_analysis": goal_analysis}


def date_resolver_node(state: LifeInboxState):
    phrase = state["goal_analysis"].deadline_phrase

    if not phrase:
        return {"deadline_resolution": None}

    return {"deadline_resolution": resolve_date_phrase(phrase)}


def deadline_confirmation_node(state: LifeInboxState):
    """Human-in-the-loop. Resume value: {"confirmed": bool, "deadline": "YYYY-MM-DD"|None}.

    Note: on resume LangGraph re-runs this node from the top; everything before
    interrupt() is cheap and side-effect free, which keeps that safe.
    """
    resolution = state.get("deadline_resolution")

    if not resolution or not resolution.get("requires_confirmation"):
        return {"deadline_confirmed": True, "confirmation_response": None}

    answer = interrupt(
        {
            "type": "deadline_confirmation",
            "question": resolution["clarification"],
            "proposed_deadline": resolution.get("proposed_deadline"),
            "original_phrase": resolution.get("original_phrase"),
        }
    )

    if not isinstance(answer, dict):
        answer = {"confirmed": bool(answer)}

    new_deadline = answer.get("deadline")

    if new_deadline:
        try:
            date.fromisoformat(new_deadline)
        except (TypeError, ValueError):
            new_deadline = None

    # The user supplied a corrected date -> use it and continue.
    if new_deadline:
        return {
            "deadline_resolution": {
                **resolution,
                "proposed_deadline": new_deadline,
                "requires_confirmation": False,
            },
            "deadline_confirmed": True,
            "confirmation_response": str(answer),
        }

    return {
        "deadline_confirmed": bool(answer.get("confirmed", False)),
        "confirmation_response": str(answer),
    }


def research_node(state: LifeInboxState):
    goal_analysis = state["goal_analysis"]

    if not goal_analysis.requires_research:
        return {"research_results": []}

    # research_goal() already degrades to [] if Tavily fails.
    return {
        "research_results": research_goal(
            goal=goal_analysis.goal,
            preferences=goal_analysis.preferences,
        )
    }


def _deadline_from_state(state: LifeInboxState) -> date | None:
    resolution = state.get("deadline_resolution")
    value = resolution.get("proposed_deadline") if resolution else None
    return date.fromisoformat(value) if value else None

PLAN_JSON_SHAPE = """
{
  "goal": "string",
  "summary": "one or two sentences",
  "tasks": [
    {
      "task_id": "task_1",
      "title": "Short task title",
      "description": "What exactly to do",
      "estimated_minutes": 60,
      "depends_on": [],
      "resource_urls": []
    }
  ]
}
"""
def plan_generator_node(state: LifeInboxState):
    goal_analysis = state["goal_analysis"]
    research_results = state.get("research_results", [])
    deadline = _deadline_from_state(state)

    start_date = get_local_now().date() + timedelta(days=1)
    capacity_note = ""

    if deadline:
        days_available = max((deadline - start_date).days + 1, 1)
        budget = days_available * DAILY_CAPACITY_MINUTES
        capacity_note = (
            f"Scheduling constraint: {days_available} day(s) are available at "
            f"{DAILY_CAPACITY_MINUTES} minutes/day. The TOTAL of all "
            f"estimated_minutes must not exceed {budget}."
        )

    feedback_parts = []
    if state.get("plan_feedback"):
        feedback_parts.append(f"User feedback on the previous plan: {state['plan_feedback']}")
    if state.get("scheduling_status") == "failed" and state.get("scheduling_message"):
        feedback_parts.append(
            f"The previous plan could not be scheduled: {state['scheduling_message']} "
            "Make the plan smaller or tasks shorter."
        )
    feedback = "\n".join(feedback_parts) or "None"

    prompt = f"""
    You are LifeInbox, an AI personal action manager.

    Create a practical, achievable plan for the user's goal.

    Goal:
    {goal_analysis.goal}

    Goal type:
    {goal_analysis.goal_type}

    Intents:
    {goal_analysis.intents}

    Preferences:
    {goal_analysis.preferences}

    Confirmed deadline:
    {deadline}

    {capacity_note}

    Research results:
    {research_results}

    Feedback to address:
    {feedback}

    Instructions:
    1. Break the goal into clear, actionable tasks.
    2. Order tasks logically.
    3. Give every task a unique task_id.
    4. Use depends_on for task dependencies.
    5. Estimate task duration in minutes.
    6. Use resource URLs only from the research results.
    7. Do not invent URLs.
    8. Do not include unnecessary tasks.
    9. Make the plan specific to the user's goal.
    JSON output requirements:
    Return ONLY a valid JSON object with exactly this shape and these key names:
    {PLAN_JSON_SHAPE}
    Every task MUST have a non-empty title, description and estimated_minutes.
    Do not include Markdown formatting or code fences.
    Do not add comments
    """

    model = get_structured_llm(GoalPlan, method="json_mode")
    plan = model.invoke(prompt)

    # Enforce "no invented URLs" instead of trusting the prompt.
    allowed = {r.get("url") for r in research_results if r.get("url")}
    plan = plan.model_copy(
        update={
            "tasks": [
                t.model_copy(
                    update={"resource_urls": [u for u in t.resource_urls if u in allowed]}
                )
                for t in plan.tasks
            ]
        }
    )

    return {
        "plan": plan,
        "plan_source": "ai",
        "plan_decision": None,
        "plan_feedback": None,
        "generation_attempts": state.get("generation_attempts", 0) + 1,
    }


def plan_scheduler_node(state: LifeInboxState):
    plan = state.get("plan")

    if plan is None:
        return {"scheduling_status": "failed", "scheduling_message": "No plan was generated."}

    if not state.get("deadline_confirmed"):
        return {"scheduling_status": "not_scheduled", "scheduling_message": "Deadline was not confirmed."}

    deadline = _deadline_from_state(state)

    if deadline is None:
        # Never invent a deadline: keep the plan unscheduled.
        return {
            "scheduling_status": "needs_deadline",
            "scheduling_message": "No deadline was provided, so tasks are not scheduled.",
        }

    start_date = get_local_now().date() + timedelta(days=1)

    try:
        scheduled = schedule_plan(
            plan=plan,
            start_date=start_date,
            deadline=deadline,
            daily_capacity_minutes=DAILY_CAPACITY_MINUTES,
        )
        return {
            "plan": scheduled,
            "scheduling_status": "scheduled",
            "scheduling_message": "Tasks were successfully scheduled.",
        }
    except PlanValidationError as error:
        return {"scheduling_status": "failed", "scheduling_message": str(error)}


def plan_review_node(state: LifeInboxState):
    """Human-in-the-loop plan approval.

    Resume value: {"decision": "approve" | "edit" | "regenerate",
                   "feedback": str | None, "plan": {...} | None}
    """
    plan = state["plan"]

    answer = interrupt(
        {
            "type": "plan_review",
            "plan": plan.model_dump(mode="json"),
            "scheduling_status": state.get("scheduling_status"),
            "scheduling_message": state.get("scheduling_message"),
        }
    )

    if not isinstance(answer, dict):
        answer = {"decision": "approve" if answer else "regenerate"}

    decision = answer.get("decision")

    if decision == "approve":
        return {"plan_decision": "approved"}

    if decision == "regenerate":
        return {
            "plan_decision": "regenerate",
            "plan_feedback": answer.get("feedback"),
            "generation_attempts": 0,
            "scheduling_status": "pending",
        }

    if decision == "edit":
        try:
            edited = GoalPlan.model_validate(answer.get("plan") or {})
        except ValidationError as error:
            return {
                "plan_decision": "invalid_edit",
                "scheduling_message": f"Edited plan was invalid: {error.errors()[0]['msg']}",
            }
        return {"plan": edited, "plan_source": "user", "plan_decision": "edited"}

    return {"plan_decision": "invalid_edit", "scheduling_message": "Unknown decision."}


def task_creation_node(state: LifeInboxState):
    """Single standalone task (create_task intent), no plan needed."""
    goal_analysis = state["goal_analysis"]
    deadline = _deadline_from_state(state)

    return {
        "task_item": TaskItem(
            task_id="task_1",
            title=goal_analysis.goal,
            description="",
            deadline=deadline,
            status="pending",
        )
    }


# -------------------------------------------------------------- routing ----
def route_after_confirmation(state: LifeInboxState):
    if not state.get("deadline_confirmed"):
        return "end"

    intents = state["goal_analysis"].intents

    # create_plan wins when the model returns both intents.
    if "create_plan" in intents:
        return "research"
    if "create_task" in intents:
        return "task_creation"
    if "research" in intents:
        return "research"
    return "end"


def route_after_research(state: LifeInboxState):
    if "create_plan" in state["goal_analysis"].intents:
        return "plan_generator"
    return "end"  # research-only request


def route_after_scheduler(state: LifeInboxState):
    # Auto-regenerate only AI plans; never overwrite a user's manual edit.
    if (
        state.get("scheduling_status") == "failed"
        and state.get("plan_source") == "ai"
        and state.get("generation_attempts", 0) < MAX_AUTO_RETRIES
    ):
        return "plan_generator"
    return "plan_review"


def route_after_review(state: LifeInboxState):
    decision = state.get("plan_decision")
    if decision == "approved":
        return "end"
    if decision == "regenerate":
        return "plan_generator"
    if decision == "edited":
        return "plan_scheduler"
    return "plan_review"  # invalid_edit -> ask again


# ---------------------------------------------------------------- build ----
def build_graph(checkpointer):
    b = StateGraph(LifeInboxState)

    b.add_node("goal_analyzer", goal_analyzer_node)
    b.add_node("date_resolver", date_resolver_node)
    b.add_node("deadline_confirmation", deadline_confirmation_node)
    b.add_node("research", research_node)
    b.add_node("plan_generator", plan_generator_node)
    b.add_node("plan_scheduler", plan_scheduler_node)
    b.add_node("plan_review", plan_review_node)
    b.add_node("task_creation", task_creation_node)

    b.add_edge(START, "goal_analyzer")
    b.add_edge("goal_analyzer", "date_resolver")
    b.add_edge("date_resolver", "deadline_confirmation")
    b.add_conditional_edges(
        "deadline_confirmation",
        route_after_confirmation,
        {"research": "research", "task_creation": "task_creation", "end": END},
    )
    b.add_conditional_edges(
        "research",
        route_after_research,
        {"plan_generator": "plan_generator", "end": END},
    )
    b.add_edge("plan_generator", "plan_scheduler")
    b.add_conditional_edges(
        "plan_scheduler",
        route_after_scheduler,
        {"plan_generator": "plan_generator", "plan_review": "plan_review"},
    )
    b.add_conditional_edges(
        "plan_review",
        route_after_review,
        {
            "plan_generator": "plan_generator",
            "plan_scheduler": "plan_scheduler",
            "plan_review": "plan_review",
            "end": END,
        },
    )
    b.add_edge("task_creation", END)

    return b.compile(checkpointer=checkpointer)


# ------------------------------------------- lifecycle (Postgres saver) ----
_pool: ConnectionPool | None = None
_graph = None


def _checkpointer_conninfo() -> str:
    url = os.environ["DATABASE_URL"]
    # SQLAlchemy URL -> plain libpq URL for psycopg_pool
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def get_graph():
    """Lazily build the compiled graph backed by the Postgres checkpointer."""
    global _pool, _graph

    if _graph is None:
        _pool = ConnectionPool(
            conninfo=_checkpointer_conninfo(),
            max_size=10,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            open=True,
        )
        saver = PostgresSaver(_pool)
        saver.setup()  # creates LangGraph's own checkpoint tables if missing
        _graph = build_graph(saver)

    return _graph


def close_graph():
    global _pool, _graph
    if _pool is not None:
        _pool.close()
    _pool = None
    _graph = None
