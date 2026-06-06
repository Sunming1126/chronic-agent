"""饮食方案API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional

from ..database.base import get_db
from ..models.diet_plan import DietPlan
from ..models.user import User

router = APIRouter(prefix="/api/diet-plan", tags=["饮食方案"])


class DietPlanCreate(BaseModel):
    user_id: int
    plan_type: str
    calorie_target: int = 1800
    carb_ratio: float = 50
    protein_ratio: float = 20
    fat_ratio: float = 30
    status: str = "执行中"


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    """统计概览"""
    total_plans = db.query(sa_func.count(DietPlan.id)).scalar() or 0
    active_plans = db.query(sa_func.count(DietPlan.id)).filter(DietPlan.status == "执行中").scalar() or 0
    pending = db.query(sa_func.count(DietPlan.id)).filter(DietPlan.status == "待调整").scalar() or 0
    return {
        "data": {
            "todayPlans": total_plans,
            "nutritionRate": 72 if active_plans > 0 else 0,
            "pendingGuide": pending,
            "updatedPlans": active_plans,
        }
    }


@router.get("/list")
def list_plans(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """膳食方案列表"""
    query = db.query(DietPlan, User).join(User, DietPlan.user_id == User.id)
    total = query.count()
    rows = query.order_by(DietPlan.update_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [
            {
                "id": p.id,
                "patientName": u.name,
                "planType": p.plan_type,
                "calorieTarget": p.calorie_target,
                "carbRatio": p.carb_ratio,
                "proteinRatio": p.protein_ratio,
                "fatRatio": p.fat_ratio,
                "status": p.status,
                "updateDate": p.update_date.strftime("%Y-%m-%d") if p.update_date else None,
            }
            for p, u in rows
        ],
        "total": total,
    }


@router.post("")
def create_plan(data: DietPlanCreate, db: Session = Depends(get_db)):
    """创建膳食方案"""
    plan = DietPlan(
        user_id=data.user_id,
        plan_type=data.plan_type,
        calorie_target=data.calorie_target,
        carb_ratio=data.carb_ratio,
        protein_ratio=data.protein_ratio,
        fat_ratio=data.fat_ratio,
        status=data.status,
    )
    db.add(plan)
    db.commit()
    return {"success": True, "data": {"id": plan.id}}


@router.put("/{plan_id}")
def update_plan(plan_id: int, data: DietPlanCreate, db: Session = Depends(get_db)):
    """更新膳食方案"""
    plan = db.query(DietPlan).filter(DietPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="方案不存在")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(plan, key, value)
    db.commit()
    return {"success": True}
