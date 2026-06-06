"""健康目标API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import date

from ..database.base import get_db
from ..models.health_goal import HealthGoal

router = APIRouter(prefix="/api/goal", tags=["健康目标"])


# --- Pydantic 模型 ---

class GoalCreate(BaseModel):
    user_id: int
    category: str  # blood_glucose/blood_pressure/weight/exercise/diet/medication
    title: str
    description: Optional[str] = None
    target_value: Optional[str] = None
    current_value: Optional[str] = None
    unit: Optional[str] = None
    start_date: Optional[date] = None
    target_date: Optional[date] = None

class GoalUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_value: Optional[str] = None
    current_value: Optional[str] = None
    unit: Optional[str] = None
    target_date: Optional[date] = None
    status: Optional[str] = None
    progress: Optional[float] = None
    ai_suggestions: Optional[str] = None


# --- API 路由 ---

@router.post("")
def create_goal(data: GoalCreate, db: Session = Depends(get_db)):
    """创建健康目标"""
    goal = HealthGoal(
        user_id=data.user_id,
        category=data.category,
        title=data.title,
        description=data.description,
        target_value=data.target_value,
        current_value=data.current_value,
        unit=data.unit,
        start_date=data.start_date or date.today(),
        target_date=data.target_date,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {"success": True, "data": _goal_to_dict(goal)}


@router.get("/{user_id}")
def get_goals(user_id: int, status: Optional[str] = None, db: Session = Depends(get_db)):
    """获取目标列表"""
    query = db.query(HealthGoal).filter(HealthGoal.user_id == user_id)
    if status:
        query = query.filter(HealthGoal.status == status)
    goals = query.order_by(desc(HealthGoal.created_at)).all()
    return {"data": [_goal_to_dict(g) for g in goals]}


@router.put("/{goal_id}")
def update_goal(goal_id: int, data: GoalUpdate, db: Session = Depends(get_db)):
    """更新目标"""
    goal = db.query(HealthGoal).filter(HealthGoal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="目标不存在")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(goal, key, value)

    db.commit()
    db.refresh(goal)
    return {"success": True, "data": _goal_to_dict(goal)}


@router.get("/progress/{user_id}")
def get_goal_progress(user_id: int, db: Session = Depends(get_db)):
    """获取目标进度汇总"""
    goals = db.query(HealthGoal).filter(HealthGoal.user_id == user_id).all()

    active = [g for g in goals if g.status == "active"]
    achieved = [g for g in goals if g.status == "achieved"]
    failed = [g for g in goals if g.status == "failed"]

    return {
        "data": {
            "total": len(goals),
            "active": len(active),
            "achieved": len(achieved),
            "failed": len(failed),
            "avg_progress": round(sum(g.progress or 0 for g in active) / len(active), 1) if active else 0,
            "goals": [_goal_to_dict(g) for g in active],
        }
    }


# --- 辅助函数 ---

def _goal_to_dict(g: HealthGoal) -> dict:
    return {
        "id": g.id,
        "user_id": g.user_id,
        "category": g.category,
        "title": g.title,
        "description": g.description,
        "target_value": g.target_value,
        "current_value": g.current_value,
        "unit": g.unit,
        "start_date": str(g.start_date) if g.start_date else None,
        "target_date": str(g.target_date) if g.target_date else None,
        "status": g.status,
        "progress": g.progress,
        "ai_suggestions": g.ai_suggestions,
        "created_at": g.created_at.strftime("%Y-%m-%d %H:%M:%S") if g.created_at else None,
    }
