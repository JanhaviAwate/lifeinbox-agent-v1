
from typing import Literal

from pydantic import BaseModel, Field


class DeadlineInterpretation(BaseModel):
    deadline_type: Literal[
        "relative_days",
        "relative_weeks",
        "specific_date",
        "weekend",
        "none",
        "ambiguous",
    ]

    duration_days: int | None = Field(
        default=None,
        description="Number of days from today for a relative deadline",
    )

    specific_date: str | None = Field(
        default=None,
        description="Specific deadline date in YYYY-MM-DD format",
    )

    original_phrase: str | None = None

    clarification: str | None = None
