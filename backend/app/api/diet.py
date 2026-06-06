"""饮食记录API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, func as sqlfunc
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta

from ..database.base import get_db
from ..models.diet import DietRecord

router = APIRouter(prefix="/api/diet", tags=["饮食记录"])


# --- Pydantic 模型 ---

class DietCreate(BaseModel):
    user_id: int
    meal_type: str  # breakfast/lunch/dinner/snack
    food_items: Optional[list] = None  # [{"name":"米饭","amount":"150g","calories":174}]
    total_calories: Optional[float] = 0
    total_carbs: Optional[float] = 0
    total_protein: Optional[float] = 0
    total_fat: Optional[float] = 0
    total_sodium: Optional[float] = 0
    meal_time: Optional[datetime] = None
    blood_glucose_before: Optional[float] = None
    blood_glucose_after: Optional[float] = None
    ai_analysis: Optional[str] = None
    notes: Optional[str] = None


# --- API 路由 ---

@router.post("")
def add_diet(data: DietCreate, db: Session = Depends(get_db)):
    """记录一餐饮食"""
    # 自动计算营养总量
    total_cal = data.total_calories
    total_carb = data.total_carbs
    total_prot = data.total_protein
    total_f = data.total_fat

    if data.food_items and total_cal == 0:
        for item in data.food_items:
            total_cal += item.get("calories", 0)
            total_carb += item.get("carbs", 0)
            total_prot += item.get("protein", 0)
            total_f += item.get("fat", 0)

    record = DietRecord(
        user_id=data.user_id,
        meal_type=data.meal_type,
        food_items=data.food_items,
        total_calories=total_cal,
        total_carbs=total_carb,
        total_protein=total_prot,
        total_fat=total_f,
        total_sodium=data.total_sodium,
        meal_time=data.meal_time or datetime.now(),
        blood_glucose_before=data.blood_glucose_before,
        blood_glucose_after=data.blood_glucose_after,
        ai_analysis=data.ai_analysis,
        notes=data.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"success": True, "data": _diet_to_dict(record)}


@router.get("/{user_id}")
def get_diet_records(user_id: int, days: int = 7, limit: int = 30, db: Session = Depends(get_db)):
    """获取饮食记录"""
    start_date = datetime.now() - timedelta(days=days)
    records = db.query(DietRecord).filter(
        and_(
            DietRecord.user_id == user_id,
            DietRecord.meal_time >= start_date
        )
    ).order_by(desc(DietRecord.meal_time)).limit(limit).all()
    return {"data": [_diet_to_dict(r) for r in records]}


@router.get("/analysis/{user_id}")
def get_diet_analysis(user_id: int, days: int = 7, db: Session = Depends(get_db)):
    """获取饮食分析（日/周汇总）"""
    start_date = datetime.now() - timedelta(days=days)
    records = db.query(DietRecord).filter(
        and_(
            DietRecord.user_id == user_id,
            DietRecord.meal_time >= start_date
        )
    ).all()

    if not records:
        return {"data": {"message": f"最近{days}天没有饮食记录", "days": days}}

    total_calories = sum(r.total_calories or 0 for r in records)
    total_carbs = sum(r.total_carbs or 0 for r in records)
    total_protein = sum(r.total_protein or 0 for r in records)
    total_fat = sum(r.total_fat or 0 for r in records)
    total_sodium = sum(r.total_sodium or 0 for r in records)

    num_days = max(days, 1)
    meal_count = len(records)

    # 按餐次分组统计
    by_meal = {}
    for r in records:
        mt = r.meal_type
        if mt not in by_meal:
            by_meal[mt] = {"count": 0, "calories": 0}
        by_meal[mt]["count"] += 1
        by_meal[mt]["calories"] += r.total_calories or 0

    return {
        "data": {
            "period_days": days,
            "total_meals": meal_count,
            "avg_daily_calories": round(total_calories / num_days, 1),
            "avg_daily_carbs": round(total_carbs / num_days, 1),
            "avg_daily_protein": round(total_protein / num_days, 1),
            "avg_daily_fat": round(total_fat / num_days, 1),
            "avg_daily_sodium": round(total_sodium / num_days, 1),
            "by_meal_type": by_meal,
            "total_calories": round(total_calories, 1),
        }
    }


# --- 辅助函数 ---

def _diet_to_dict(r: DietRecord) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "meal_type": r.meal_type,
        "food_items": r.food_items,
        "total_calories": r.total_calories,
        "total_carbs": r.total_carbs,
        "total_protein": r.total_protein,
        "total_fat": r.total_fat,
        "total_sodium": r.total_sodium,
        "meal_time": r.meal_time.strftime("%Y-%m-%d %H:%M") if r.meal_time else None,
        "blood_glucose_before": r.blood_glucose_before,
        "blood_glucose_after": r.blood_glucose_after,
        "ai_analysis": r.ai_analysis,
        "notes": r.notes,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }
