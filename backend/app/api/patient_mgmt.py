"""患者管理 API — 医生视角的患者列表 + 摘要"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Optional

from ..database.base import get_db
from ..models.user import User
from ..models.patient_profile import PatientProfile

router = APIRouter(prefix="/api/patient-mgmt", tags=["患者管理"])


@router.get("/list")
def list_patients(
    keyword: str = Query("", description="姓名/手机/身份证模糊搜索"),
    disease_type: Optional[str] = Query(None, description="diabetes/hypertension/both"),
    management_level: Optional[str] = Query(None),
    gender: Optional[str] = Query(None),
    age_min: Optional[int] = Query(None),
    age_max: Optional[int] = Query(None),
    sort_by: str = Query("name", description="name/enrollment_date/management_level/age"),
    sort_order: str = Query("asc", description="asc/desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = (
        db.query(User, PatientProfile)
        .outerjoin(PatientProfile, PatientProfile.user_id == User.id)
    )

    # 筛选
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(
            or_(
                User.name.ilike(like),
                User.phone.ilike(like),
                PatientProfile.id_card_no.ilike(like),
            )
        )
    if disease_type:
        q = q.filter(User.disease_type == disease_type)
    if management_level:
        q = q.filter(PatientProfile.management_level == management_level)
    if gender:
        q = q.filter(User.gender == gender)
    if age_min is not None:
        q = q.filter(User.age >= age_min)
    if age_max is not None:
        q = q.filter(User.age <= age_max)

    # 总数
    total = q.count()

    # 排序
    sort_map = {
        "name": User.name,
        "age": User.age,
        "enrollment_date": PatientProfile.enrollment_date,
        "management_level": PatientProfile.management_level,
    }
    sort_col = sort_map.get(sort_by, User.name)
    q = q.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())

    # 分页
    rows = q.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for user, profile in rows:
        completed_steps = profile.completed_steps if profile and profile.completed_steps else []
        items.append({
            "id": user.id,
            "name": user.name,
            "gender": user.gender,
            "age": user.age,
            "phone": user.phone,
            "disease_type": user.disease_type.value if user.disease_type else None,
            "management_level": profile.management_level if profile else None,
            "managing_doctor": profile.managing_institution if profile else None,
            "enrollment_date": str(profile.enrollment_date) if profile and profile.enrollment_date else None,
            "risk_level": profile.risk_level if profile else None,
            "diseases": profile.diseases if profile else None,
            "completed_steps": len(completed_steps) if isinstance(completed_steps, list) else 0,
            "total_steps": 8,
            "id_card_no": profile.id_card_no if profile else None,
            "insurance_type": profile.insurance_type if profile else None,
            "home_address": profile.home_address if profile else None,
            "next_followup_date": str(profile.next_followup_date) if profile and profile.next_followup_date else None,
            "diagnosis_date": str(user.diagnosis_date.date()) if user.diagnosis_date else None,
            "patient_source": user.patient_source,  # 兼容旧字段，后续从 Encounter 推导
        })

    return {
        "data": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{user_id}/summary")
def get_patient_summary(user_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(User, PatientProfile)
        .outerjoin(PatientProfile, PatientProfile.user_id == User.id)
        .filter(User.id == user_id)
        .first()
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Patient not found")

    user, profile = row
    return {
        "data": {
            "id": user.id,
            "name": user.name,
            "gender": user.gender,
            "age": user.age,
            "phone": user.phone,
            "disease_type": user.disease_type.value if user.disease_type else None,
            "management_level": profile.management_level if profile else None,
            "risk_level": profile.risk_level if profile else None,
            "diseases": profile.diseases if profile else None,
        }
    }
