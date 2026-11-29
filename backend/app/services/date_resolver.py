
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from app.models.deadline import DeadlineInterpretation
from app.services.llm_factory import get_structured_llm

load_dotenv()

TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_local_now() -> datetime:
    return datetime.now(TIMEZONE)


def interpret_deadline(
    phrase: str,
    today: date,
) -> DeadlineInterpretation:

    structured_model = get_structured_llm(
        DeadlineInterpretation
    )

    prompt = f"""
    Today's date is {today.isoformat()}.

    Interpret this deadline phrase:
    "{phrase}"

    Return the deadline interpretation.

    Rules:
    1. "in the next 7 days" means relative_days with duration_days=7.
    2. "within 3 days" means relative_days with duration_days=3.
    3. "in 2 weeks" means relative_weeks with duration_days=14.
    4. For a specific date, return specific_date in YYYY-MM-DD.
    5. For "this weekend" or "next weekend", return weekend.
    6. If no deadline exists, return none.
    7. If the phrase is unclear, return ambiguous.
    8. Do not invent a deadline.
    9. Do not return a calculated date for relative durations.
    """

    result = structured_model.invoke(prompt)

    return result



def resolve_date_phrase(
    phrase: str | None,
    reference_date: date | None = None,
) -> dict:

    today = reference_date or get_local_now().date()

    if not phrase:
        return {
            "original_phrase": None,
            "proposed_deadline": None,
            "requires_confirmation": False,
            "clarification": None,
        }

    interpretation = interpret_deadline(
        phrase=phrase,
        today=today,
    )

    deadline_type = interpretation.deadline_type

    # No deadline provided
    if deadline_type == "none":
        return {
            "original_phrase": phrase,
            "proposed_deadline": None,
            "requires_confirmation": False,
            "clarification": None,
        }

    # Relative duration
    if deadline_type in {
        "relative_days",
        "relative_weeks",
    }:

        if interpretation.duration_days is None:
            return {
                "original_phrase": phrase,
                "proposed_deadline": None,
                "requires_confirmation": True,
                "clarification": (
                    "Could you specify the deadline?"
                ),
            }

        proposed_date = today + timedelta(
            days=interpretation.duration_days
        )

        return {
            "original_phrase": phrase,
            "proposed_deadline": proposed_date.isoformat(),
            "requires_confirmation": True,
            "clarification": (
                f"You want to complete this by "
                f"{proposed_date.strftime('%B %d, %Y')}. "
                "Is that correct?"
            ),
        }

    # Specific date
    if deadline_type == "specific_date":

        if not interpretation.specific_date:
            return {
                "original_phrase": phrase,
                "proposed_deadline": None,
                "requires_confirmation": True,
                "clarification": (
                    "Could you specify the exact date?"
                ),
            }

        try:
            proposed_date = date.fromisoformat(
                interpretation.specific_date
            )
        except ValueError:
            return {
                "original_phrase": phrase,
                "proposed_deadline": None,
                "requires_confirmation": True,
                "clarification": (
                    "I couldn't interpret that date. "
                    "Could you specify it clearly?"
                ),
            }

        return {
            "original_phrase": phrase,
            "proposed_deadline": proposed_date.isoformat(),
            "requires_confirmation": True,
            "clarification": (
                f"Should I set your deadline to "
                f"{proposed_date.strftime('%B %d, %Y')}?"
            ),
        }

    # Weekend
    if deadline_type == "weekend":

        days_until_saturday = (
            5 - today.weekday()
        ) % 7

        saturday = today + timedelta(
            days=days_until_saturday
        )

        if "next weekend" in phrase.lower():
            saturday += timedelta(days=7)

        sunday = saturday + timedelta(days=1)

        return {
            "original_phrase": phrase,
            "proposed_deadline": sunday.isoformat(),
            "requires_confirmation": True,
            "clarification": (
                f"Do you mean this weekend, "
                f"{saturday.strftime('%B %d')}–"
                f"{sunday.strftime('%B %d, %Y')}?"
            ),
        }

    # Ambiguous deadline
    return {
        "original_phrase": phrase,
        "proposed_deadline": None,
        "requires_confirmation": True,
        "clarification": (
            interpretation.clarification
            or "Could you clarify your deadline?"
        ),
    }
