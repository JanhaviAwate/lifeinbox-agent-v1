import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.db_models import Plan, User
from app.schemas.plan import PlanDetail, PlanOut
from app.security import get_current_user

router = APIRouter(prefix="/api/plans", tags=["plans"])


@router.get("", response_model=list[PlanOut])
def list_plans(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(Plan).where(Plan.user_id == user.id).order_by(Plan.created_at.desc())
    ).all()


@router.get("/{plan_id}", response_model=PlanDetail)
def get_plan(
    plan_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    plan = db.scalar(
        select(Plan)
        .where(Plan.id == plan_id, Plan.user_id == user.id)
        .options(selectinload(Plan.tasks))
    )
    if plan is None:
        raise HTTPException(404, "Plan not found")
    return plan
