"""用药管理API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta, date

from ..database.base import get_db
from ..models.medication import Medication, MedicationLog

router = APIRouter(prefix="/api/medication", tags=["用药管理"])


# --- Pydantic 模型 ---

class MedicationCreate(BaseModel):
    user_id: int
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    time_slots: Optional[list] = None
    purpose: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    side_effects: Optional[str] = None
    notes: Optional[str] = None

class MedicationUpdate(BaseModel):
    name: Optional[str] = None
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    time_slots: Optional[list] = None
    purpose: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None
    side_effects: Optional[str] = None
    notes: Optional[str] = None

class MedicationLogCreate(BaseModel):
    user_id: int
    medication_id: int
    scheduled_time: Optional[datetime] = None
    taken_time: Optional[datetime] = None
    status: str = "taken"  # taken/missed/skipped
    notes: Optional[str] = None


# --- API 路由 ---

@router.post("")
def add_medication(data: MedicationCreate, db: Session = Depends(get_db)):
    """添加药物"""
    medication = Medication(
        user_id=data.user_id,
        name=data.name,
        dosage=data.dosage,
        frequency=data.frequency,
        time_slots=data.time_slots,
        purpose=data.purpose,
        start_date=data.start_date or date.today(),
        end_date=data.end_date,
        side_effects=data.side_effects,
        notes=data.notes,
    )
    db.add(medication)
    db.commit()
    db.refresh(medication)
    return {"success": True, "data": _medication_to_dict(medication)}


@router.get("/{user_id}")
def get_medications(user_id: int, active_only: bool = True, db: Session = Depends(get_db)):
    """获取用户药物列表"""
    query = db.query(Medication).filter(Medication.user_id == user_id)
    if active_only:
        query = query.filter(Medication.is_active == True)
    medications = query.order_by(desc(Medication.created_at)).all()
    return {"data": [_medication_to_dict(m) for m in medications]}


@router.put("/{medication_id}")
def update_medication(medication_id: int, data: MedicationUpdate, db: Session = Depends(get_db)):
    """修改药物信息"""
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not medication:
        raise HTTPException(status_code=404, detail="药物不存在")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(medication, key, value)

    db.commit()
    db.refresh(medication)
    return {"success": True, "data": _medication_to_dict(medication)}


@router.delete("/{medication_id}")
def deactivate_medication(medication_id: int, db: Session = Depends(get_db)):
    """停用药物"""
    medication = db.query(Medication).filter(Medication.id == medication_id).first()
    if not medication:
        raise HTTPException(status_code=404, detail="药物不存在")
    medication.is_active = False
    db.commit()
    return {"success": True, "message": f"已停用药物：{medication.name}"}


@router.post("/log")
def add_medication_log(data: MedicationLogCreate, db: Session = Depends(get_db)):
    """记录服药打卡"""
    log = MedicationLog(
        user_id=data.user_id,
        medication_id=data.medication_id,
        scheduled_time=data.scheduled_time,
        taken_time=data.taken_time or datetime.now(),
        status=data.status,
        notes=data.notes,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"success": True, "data": _log_to_dict(log)}


@router.get("/log/{user_id}")
def get_medication_logs(user_id: int, days: int = 7, db: Session = Depends(get_db)):
    """获取服药记录"""
    start_date = datetime.now() - timedelta(days=days)
    logs = db.query(MedicationLog).filter(
        and_(
            MedicationLog.user_id == user_id,
            MedicationLog.created_at >= start_date
        )
    ).order_by(desc(MedicationLog.created_at)).all()

    # 关联药物名称
    result = []
    for log in logs:
        d = _log_to_dict(log)
        med = db.query(Medication).filter(Medication.id == log.medication_id).first()
        d["medication_name"] = med.name if med else "未知"
        result.append(d)

    return {"data": result}


@router.get("/adherence/{user_id}")
def get_adherence(user_id: int, days: int = 7, db: Session = Depends(get_db)):
    """用药依从性统计"""
    start_date = datetime.now() - timedelta(days=days)
    logs = db.query(MedicationLog).filter(
        and_(
            MedicationLog.user_id == user_id,
            MedicationLog.created_at >= start_date
        )
    ).all()

    total = len(logs)
    taken = sum(1 for l in logs if l.status == "taken")
    missed = sum(1 for l in logs if l.status == "missed")
    skipped = sum(1 for l in logs if l.status == "skipped")
    adherence_rate = round(taken / total * 100, 1) if total > 0 else 0

    return {
        "data": {
            "period_days": days,
            "total_scheduled": total,
            "taken": taken,
            "missed": missed,
            "skipped": skipped,
            "adherence_rate": adherence_rate,
        }
    }


# --- 辅助函数 ---

def _medication_to_dict(m: Medication) -> dict:
    return {
        "id": m.id,
        "user_id": m.user_id,
        "name": m.name,
        "dosage": m.dosage,
        "frequency": m.frequency,
        "time_slots": m.time_slots,
        "purpose": m.purpose,
        "start_date": str(m.start_date) if m.start_date else None,
        "end_date": str(m.end_date) if m.end_date else None,
        "is_active": m.is_active,
        "side_effects": m.side_effects,
        "notes": m.notes,
        "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S") if m.created_at else None,
    }


def _log_to_dict(log: MedicationLog) -> dict:
    return {
        "id": log.id,
        "user_id": log.user_id,
        "medication_id": log.medication_id,
        "scheduled_time": log.scheduled_time.strftime("%Y-%m-%d %H:%M") if log.scheduled_time else None,
        "taken_time": log.taken_time.strftime("%Y-%m-%d %H:%M") if log.taken_time else None,
        "status": log.status,
        "notes": log.notes,
        "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S") if log.created_at else None,
    }
