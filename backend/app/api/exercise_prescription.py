"""运动处方API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional

from ..database.base import get_db
from ..models.exercise_prescription import ExercisePrescription
from ..models.user import User

router = APIRouter(prefix="/api/exercise-prescription", tags=["运动处方"])


class PrescriptionCreate(BaseModel):
    user_id: int
    exercise_type: str
    duration: int = 30
    frequency: str = "每周3次"
    intensity: str = "中"
    calories_burned: Optional[float] = None
    notes: Optional[str] = None


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    """统计概览"""
    total = db.query(sa_func.count(ExercisePrescription.id)).scalar() or 0
    active = db.query(sa_func.count(ExercisePrescription.id)).filter(ExercisePrescription.status == "执行中").scalar() or 0
    avg_dur = db.query(sa_func.avg(ExercisePrescription.duration)).scalar() or 0
    compliance = round(active / total * 100, 0) if total > 0 else 0
    return {
        "data": {
            "todayExercisers": active,
            "avgDuration": round(avg_dur),
            "complianceRate": compliance,
            "prescriptionCount": total,
        }
    }


@router.get("/list")
def list_prescriptions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """运动处方列表"""
    query = db.query(ExercisePrescription, User).join(User, ExercisePrescription.user_id == User.id)
    total = query.count()
    rows = query.order_by(ExercisePrescription.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [
            {
                "id": p.id,
                "patientName": u.name,
                "exerciseType": p.exercise_type,
                "duration": p.duration,
                "frequency": p.frequency,
                "intensity": p.intensity,
                "caloriesBurned": p.calories_burned or 0,
                "prescriptionStatus": p.status,
                "lastExerciseDate": p.last_exercise_date.strftime("%Y-%m-%d") if p.last_exercise_date else None,
                "notes": p.notes,
            }
            for p, u in rows
        ],
        "total": total,
    }


@router.post("")
def create_prescription(data: PrescriptionCreate, db: Session = Depends(get_db)):
    """创建运动处方"""
    # 估算热量消耗
    cal = data.calories_burned
    if not cal:
        cal_map = {"快走": 4.5, "慢跑": 7.0, "游泳": 8.0, "骑车": 6.0, "太极拳": 3.5, "瑜伽": 3.0, "抗阻训练": 6.5}
        rate = cal_map.get(data.exercise_type, 5.0)
        cal = round(rate * data.duration)

    p = ExercisePrescription(
        user_id=data.user_id,
        exercise_type=data.exercise_type,
        duration=data.duration,
        frequency=data.frequency,
        intensity=data.intensity,
        calories_burned=cal,
        notes=data.notes,
        status="执行中",
    )
    db.add(p)
    db.commit()
    return {"success": True, "data": {"id": p.id}}


@router.put("/{prescription_id}")
def update_prescription(prescription_id: int, data: PrescriptionCreate, db: Session = Depends(get_db)):
    """更新运动处方"""
    p = db.query(ExercisePrescription).filter(ExercisePrescription.id == prescription_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="处方不存在")
    for key, value in data.model_dump(exclude_unset=True).items():
        if key != "user_id":
            setattr(p, key, value)
    db.commit()
    return {"success": True}
