"""运动记录API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from ..database.base import get_db
from ..models.exercise import ExerciseRecord

router = APIRouter(prefix="/api/exercise", tags=["运动记录"])


# --- Pydantic 模型 ---

class ExerciseCreate(BaseModel):
    user_id: int
    exercise_type: str  # walking/jogging/swimming/cycling/tai_chi/other
    duration: int  # 时长(分钟)
    intensity: Optional[str] = "medium"  # low/medium/high
    calories_burned: Optional[float] = 0
    heart_rate_avg: Optional[int] = None
    blood_glucose_before: Optional[float] = None
    blood_glucose_after: Optional[float] = None
    blood_pressure_before: Optional[str] = None
    blood_pressure_after: Optional[str] = None
    exercise_time: Optional[datetime] = None
    notes: Optional[str] = None


# --- 卡路里估算 ---

CALORIES_PER_MIN = {
    "walking": 4.0,
    "jogging": 8.0,
    "swimming": 7.0,
    "cycling": 6.0,
    "tai_chi": 3.5,
    "yoga": 3.0,
    "other": 5.0,
}


# --- API 路由 ---

@router.post("")
def add_exercise(data: ExerciseCreate, db: Session = Depends(get_db)):
    """记录运动"""
    calories = data.calories_burned
    if not calories or calories == 0:
        rate = CALORIES_PER_MIN.get(data.exercise_type, 5.0)
        intensity_multiplier = {"low": 0.8, "medium": 1.0, "high": 1.3}.get(data.intensity, 1.0)
        calories = round(rate * data.duration * intensity_multiplier, 1)

    record = ExerciseRecord(
        user_id=data.user_id,
        exercise_type=data.exercise_type,
        duration=data.duration,
        intensity=data.intensity,
        calories_burned=calories,
        heart_rate_avg=data.heart_rate_avg,
        blood_glucose_before=data.blood_glucose_before,
        blood_glucose_after=data.blood_glucose_after,
        blood_pressure_before=data.blood_pressure_before,
        blood_pressure_after=data.blood_pressure_after,
        exercise_time=data.exercise_time or datetime.now(),
        notes=data.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"success": True, "data": _exercise_to_dict(record)}


@router.get("/{user_id}")
def get_exercises(user_id: int, days: int = 7, limit: int = 30, db: Session = Depends(get_db)):
    """获取运动记录"""
    start_date = datetime.now() - timedelta(days=days)
    records = db.query(ExerciseRecord).filter(
        and_(
            ExerciseRecord.user_id == user_id,
            ExerciseRecord.exercise_time >= start_date
        )
    ).order_by(desc(ExerciseRecord.exercise_time)).limit(limit).all()
    return {"data": [_exercise_to_dict(r) for r in records]}


@router.get("/analysis/{user_id}")
def get_exercise_analysis(user_id: int, days: int = 7, db: Session = Depends(get_db)):
    """运动分析（周汇总、对血糖影响）"""
    start_date = datetime.now() - timedelta(days=days)
    records = db.query(ExerciseRecord).filter(
        and_(
            ExerciseRecord.user_id == user_id,
            ExerciseRecord.exercise_time >= start_date
        )
    ).all()

    if not records:
        return {"data": {"message": f"最近{days}天没有运动记录", "days": days}}

    total_duration = sum(r.duration for r in records)
    total_calories = sum(r.calories_burned or 0 for r in records)

    # 按运动类型分组
    by_type = {}
    for r in records:
        t = r.exercise_type
        if t not in by_type:
            by_type[t] = {"count": 0, "total_duration": 0, "total_calories": 0}
        by_type[t]["count"] += 1
        by_type[t]["total_duration"] += r.duration
        by_type[t]["total_calories"] += r.calories_burned or 0

    # 血糖影响分析
    glucose_impact = []
    for r in records:
        if r.blood_glucose_before and r.blood_glucose_after:
            glucose_impact.append({
                "exercise_type": r.exercise_type,
                "duration": r.duration,
                "before": r.blood_glucose_before,
                "after": r.blood_glucose_after,
                "change": round(r.blood_glucose_after - r.blood_glucose_before, 2),
            })

    weekly_target = 150  # 每周运动目标（分钟）
    progress = round(total_duration / weekly_target * 100, 1) if days >= 7 else None

    return {
        "data": {
            "period_days": days,
            "total_sessions": len(records),
            "total_duration": total_duration,
            "total_calories": round(total_calories, 1),
            "avg_duration_per_session": round(total_duration / len(records), 1),
            "by_type": by_type,
            "glucose_impact": glucose_impact,
            "weekly_target_progress": progress,
        }
    }


# --- 辅助函数 ---

def _exercise_to_dict(r: ExerciseRecord) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "exercise_type": r.exercise_type,
        "duration": r.duration,
        "intensity": r.intensity,
        "calories_burned": r.calories_burned,
        "heart_rate_avg": r.heart_rate_avg,
        "blood_glucose_before": r.blood_glucose_before,
        "blood_glucose_after": r.blood_glucose_after,
        "blood_pressure_before": r.blood_pressure_before,
        "blood_pressure_after": r.blood_pressure_after,
        "exercise_time": r.exercise_time.strftime("%Y-%m-%d %H:%M") if r.exercise_time else None,
        "notes": r.notes,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }
