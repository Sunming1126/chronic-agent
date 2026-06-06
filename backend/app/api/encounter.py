"""就诊记录 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.encounter import Encounter
from ..models.user import User
from ..models.patient_profile import PatientProfile

router = APIRouter(prefix="/api/encounter", tags=["就诊记录"])


# ==================== Schemas ====================

class EncounterCreate(BaseModel):
    user_id: int
    encounter_type: str  # outpatient / inpatient / exam
    encounter_date: datetime
    department: Optional[str] = None
    doctor_name: Optional[str] = None
    diagnosis: Optional[str] = None
    summary: Optional[str] = None
    detail: Optional[dict] = None
    status: str = "completed"
    auto_enroll: bool = True  # 自动建档（有则跳过，无则新建）


class EncounterUpdate(BaseModel):
    encounter_type: Optional[str] = None
    encounter_date: Optional[datetime] = None
    department: Optional[str] = None
    doctor_name: Optional[str] = None
    diagnosis: Optional[str] = None
    summary: Optional[str] = None
    detail: Optional[dict] = None
    status: Optional[str] = None


# ==================== API 端点 ====================

@router.get("/list")
def list_encounters(
    user_id: Optional[int] = Query(None, description="患者ID"),
    encounter_type: Optional[str] = Query(None, description="类型: outpatient/inpatient/exam"),
    keyword: Optional[str] = Query(None, description="患者姓名模糊搜索"),
    date_start: Optional[str] = Query(None),
    date_end: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """就诊记录列表"""
    q = (
        db.query(Encounter, User)
        .outerjoin(User, Encounter.user_id == User.id)
    )

    if user_id:
        q = q.filter(Encounter.user_id == user_id)
    if encounter_type:
        q = q.filter(Encounter.encounter_type == encounter_type)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(User.name.ilike(like), User.phone.ilike(like)))
    if date_start:
        q = q.filter(Encounter.encounter_date >= date_start)
    if date_end:
        q = q.filter(Encounter.encounter_date <= date_end)

    total = q.count()
    rows = (
        q.order_by(desc(Encounter.encounter_date))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = []
    for enc, user in rows:
        items.append({
            "id": enc.id,
            "userId": enc.user_id,
            "patientName": user.name if user else "",
            "gender": user.gender if user else "",
            "age": user.age if user else None,
            "phone": user.phone if user else "",
            "encounterType": enc.encounter_type,
            "encounterDate": enc.encounter_date.strftime("%Y-%m-%d %H:%M") if enc.encounter_date else "",
            "department": enc.department or "",
            "doctorName": enc.doctor_name or "",
            "diagnosis": enc.diagnosis or "",
            "summary": enc.summary or "",
            "detail": enc.detail,
            "status": enc.status,
            "createdAt": enc.created_at.strftime("%Y-%m-%d") if enc.created_at else "",
        })

    return {"data": items, "total": total, "page": page, "page_size": page_size}


@router.get("/detail/{encounter_id}")
def get_encounter(encounter_id: int, db: Session = Depends(get_db)):
    """就诊详情"""
    enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not enc:
        raise HTTPException(status_code=404, detail="就诊记录不存在")

    user = db.query(User).filter(User.id == enc.user_id).first()

    return {
        "data": {
            "id": enc.id,
            "userId": enc.user_id,
            "patientName": user.name if user else "",
            "gender": user.gender if user else "",
            "age": user.age if user else None,
            "phone": user.phone if user else "",
            "encounterType": enc.encounter_type,
            "encounterDate": enc.encounter_date.strftime("%Y-%m-%d %H:%M") if enc.encounter_date else "",
            "department": enc.department or "",
            "doctorName": enc.doctor_name or "",
            "diagnosis": enc.diagnosis or "",
            "summary": enc.summary or "",
            "detail": enc.detail,
            "status": enc.status,
            "createdAt": enc.created_at.strftime("%Y-%m-%d") if enc.created_at else "",
        }
    }


@router.post("/create")
def create_encounter(req: EncounterCreate, db: Session = Depends(get_db)):
    """新建就诊记录（可选自动建档）"""
    # 验证患者存在
    user = db.query(User).filter(User.id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    enc = Encounter(
        user_id=req.user_id,
        encounter_type=req.encounter_type,
        encounter_date=req.encounter_date,
        department=req.department,
        doctor_name=req.doctor_name,
        diagnosis=req.diagnosis,
        summary=req.summary,
        detail=req.detail,
        status=req.status,
    )
    db.add(enc)
    db.flush()

    # 自动建档：有则跳过，无则新建空档案
    profile_created = False
    if req.auto_enroll:
        existing_profile = db.query(PatientProfile).filter(
            PatientProfile.user_id == req.user_id
        ).first()
        if not existing_profile:
            profile = PatientProfile(
                user_id=req.user_id,
                source_encounter_id=enc.id,
            )
            db.add(profile)
            profile_created = True

    db.commit()
    db.refresh(enc)

    return {
        "data": {
            "id": enc.id,
            "message": "就诊记录已创建",
            "profileCreated": profile_created,
        }
    }


@router.put("/update/{encounter_id}")
def update_encounter(encounter_id: int, req: EncounterUpdate, db: Session = Depends(get_db)):
    """更新就诊记录"""
    enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not enc:
        raise HTTPException(status_code=404, detail="就诊记录不存在")

    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(enc, field, value)

    db.commit()
    return {"data": {"id": enc.id, "message": "已更新"}}


@router.delete("/delete/{encounter_id}")
def delete_encounter(encounter_id: int, db: Session = Depends(get_db)):
    """删除就诊记录"""
    enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not enc:
        raise HTTPException(status_code=404, detail="就诊记录不存在")

    db.delete(enc)
    db.commit()
    return {"data": {"message": "已删除"}}


@router.get("/patient-history/{user_id}")
def patient_encounter_history(
    user_id: int,
    encounter_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """患者就诊历史时间线"""
    q = db.query(Encounter).filter(Encounter.user_id == user_id)
    if encounter_type:
        q = q.filter(Encounter.encounter_type == encounter_type)

    records = q.order_by(desc(Encounter.encounter_date)).all()

    items = []
    for enc in records:
        items.append({
            "id": enc.id,
            "encounterType": enc.encounter_type,
            "encounterDate": enc.encounter_date.strftime("%Y-%m-%d %H:%M") if enc.encounter_date else "",
            "department": enc.department or "",
            "doctorName": enc.doctor_name or "",
            "diagnosis": enc.diagnosis or "",
            "summary": enc.summary or "",
            "status": enc.status,
        })

    return {"data": items}


@router.get("/stats")
def encounter_stats(
    encounter_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """就诊记录统计"""
    from sqlalchemy import func as sqlfunc

    base = db.query(Encounter)
    if encounter_type:
        base = base.filter(Encounter.encounter_type == encounter_type)

    total = base.count()

    # 按类型统计
    type_stats = (
        db.query(Encounter.encounter_type, sqlfunc.count(Encounter.id))
        .group_by(Encounter.encounter_type)
        .all()
    )

    return {
        "data": {
            "total": total,
            "byType": {t: c for t, c in type_stats},
        }
    }
