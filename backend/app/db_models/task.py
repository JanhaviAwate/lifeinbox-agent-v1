import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Task(Base):
    """Persisted task. Plan-generated and manual tasks share this table.

    plan_id/goal_id are NULL for standalone manual tasks.
    depends_on holds UUID strings of other Task rows (the LLM's own
    task_ids are only kept in client_task_id for traceability).
    """

    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    goal_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("goals.id", ondelete="CASCADE"), index=True, default=None
    )
    plan_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("plans.id", ondelete="CASCADE"), index=True, default=None
    )
    client_task_id: Mapped[str | None] = mapped_column(String(100), default=None)

    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    source: Mapped[str] = mapped_column(String(10), default="manual")  # ai | manual

    deadline: Mapped[date | None] = mapped_column(Date, default=None)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer, default=None)
    scheduled_start: Mapped[date | None] = mapped_column(Date, default=None)
    scheduled_end: Mapped[date | None] = mapped_column(Date, default=None)

    depends_on: Mapped[list] = mapped_column(JSONB, default=list)
    resource_urls: Mapped[list] = mapped_column(JSONB, default=list)
    position: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), default=None
    )

    goal: Mapped["Goal | None"] = relationship(back_populates="tasks")
