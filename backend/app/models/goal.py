'''
structured goal output
Schema :
    goal,
    goal_type,
    intents,
    deadline_phrase,
    preferences,
    requires_research

'''
from typing import Literal

from pydantic import BaseModel, Field


class GoalAnalysis(BaseModel): #structured output of goal
    goal: str = Field(
        description="The user's main goal, written clearly"
    )

    goal_type: Literal[ #high level categories of goals
        "learning",
        "career",
        "personal",
        "financial",
        "travel",
        "project",
        "other",
    ]

    intents: list[str] = Field( 
        description=(
            "One or more actions the user wants. "
            "Examples: create_plan, research, track_progress"
        )
    )

    deadline_phrase: str | None = Field(
        default=None,
        description=(
            "The deadline phrase exactly as expressed by "
            "the user, such as 'this weekend' or 'in 10 days'"
        ),
    )

    preferences: list[str] = Field(
        default_factory=list,
        description="Constraints or preferences mentioned by the user",
    )

    requires_research: bool = Field(
        description="Whether external information is needed"
    )
