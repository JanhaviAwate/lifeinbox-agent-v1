
from datetime import date
from pydantic import BaseModel, Field, model_validator


class PlanTask(BaseModel):
    task_id: str = Field(
        description="Unique task ID such as task_1"
    )
    title: str = Field(
        description="Short, clear title of the task"
    )
    description: str = Field(
        description="Details explaining what to do"
    )
    estimated_minutes: int = Field(
        gt=0,
        description="Estimated time required in minutes"
    )
    depends_on: list[str] = Field(
        default_factory=list,
        description="Task IDs that must be completed first"
    )
    resource_urls: list[str] = Field(
        default_factory=list,
        description="Useful resource URLs for this task"
    )
    scheduled_start: date | None = None
    scheduled_end: date | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_task_fields(cls, data):
        if not isinstance(data, dict):
            return data

        data = data.copy()

        # Normalize duration field
        if "estimated_minutes" not in data:
            data["estimated_minutes"] = data.get(
                "duration_minutes", 60
            )

        # Normalize resource field names
        raw_resources = data.get(
            "resource_urls",
            data.get("resources", [])
        ) or []

        # Ensure resources are always a list
        if not isinstance(raw_resources, list):
            raw_resources = [raw_resources]

        normalized_resources = []

        for item in raw_resources:
            if isinstance(item, dict):
                url = item.get("url")

                if url:
                    normalized_resources.append(url)

            elif isinstance(item, str) and item.strip():
                normalized_resources.append(item.strip())

        data["resource_urls"] = normalized_resources

        # Generate a title if the model did not provide one
        if not data.get("title"):
            for key in ("name","task","task_name","task_title","heading"):
                if data.get(key):
                    data["title"] = str(data[key])
                    break

        # Ensure description exists
        if not data.get("description"):
            for key in ("details","detail","task_description","instructions","notes"):
                if data.get(key):
                    data["description"] = str(data[key])
                    break

        return data


class GoalPlan(BaseModel):
    goal: str
    summary: str = ""
    tasks: list[PlanTask]
    deadline: date | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_plan_fields(cls, data):
        if not isinstance(data, dict):
            return data

        data = data.copy()

        # Ensure summary exists
        if not data.get("summary"):
            data["summary"] = data.get("goal", "")

        return data
