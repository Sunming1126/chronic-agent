"""门诊患者管理 API — 基于 Encounter 就诊记录"""

from fastapi import APIRouter, Depends, Query, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.user import User
from ..models.encounter import Encounter
from ..models.patient_profile import PatientProfile
from ..services.patient_import import generate_import_template, parse_patient_excel

router = APIRouter(prefix="/api/outpatient-patient", tags=["门诊患者"])

SOURCE = "outpatient"


@router.get("/list")
def list_patients(
    keyword: str = Query("", description="姓名/手机模糊搜索"),
    disease_type: Optional[str] = Query(None),
    management_level: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    # 查有门诊就诊记录的患者（去重取最近一次）
    from sqlalchemy import distinct
    subq = (
        db.query(
            Encounter.user_id,
            func.max(Encounter.encounter_date).label("last_visit"),
            func.count(Encounter.id).label("visit_count"),
        )
        .filter(Encounter.encounter_type == SOURCE)
        .group_by(Encounter.user_id)
        .subquery()
    )

    q = (
        db.query(User, PatientProfile, subq.c.last_visit, subq.c.visit_count)
        .join(subq, User.id == subq.c.user_id)
        .outerjoin(PatientProfile, PatientProfile.user_id == User.id)
    )

    if keyword:
        like = f"%{keyword}%"
        q = q.filter(or_(User.name.ilike(like), User.phone.ilike(like)))
    if disease_type:
        q = q.filter(User.disease_type == disease_type)
    if management_level:
        q = q.filter(PatientProfile.management_level == management_level)

    total = q.count()
    rows = q.order_by(subq.c.last_visit.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for user, profile, last_visit, visit_count in rows:
        items.append({
            "id": user.id,
            "name": user.name,
            "gender": user.gender,
            "age": user.age,
            "phone": user.phone,
            "disease_type": user.disease_type.value if user.disease_type else None,
            "management_level": profile.management_level if profile else None,
            "diagnosis_date": str(user.diagnosis_date.date()) if user.diagnosis_date else None,
            "encounter_type": SOURCE,
            "last_visit": last_visit.strftime("%Y-%m-%d") if last_visit else None,
            "visit_count": visit_count or 0,
            "created_at": user.created_at.strftime("%Y-%m-%d") if user.created_at else None,
        })

    return {"data": items, "total": total, "page": page, "page_size": page_size}


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    # 有门诊就诊记录的不同患者
    patient_ids = (
        db.query(Encounter.user_id)
        .filter(Encounter.encounter_type == SOURCE)
        .distinct()
        .subquery()
    )
    base = db.query(User).filter(User.id.in_(db.query(patient_ids.c.user_id)))
    total = base.count()
    diabetes = base.filter(User.disease_type == "diabetes").count()
    hypertension = base.filter(User.disease_type == "hypertension").count()
    both = base.filter(User.disease_type == "both").count()

    return {
        "data": {
            "total": total,
            "diabetes": diabetes,
            "hypertension": hypertension,
            "both": both,
        }
    }


@router.post("/import")
async def import_patients(file: UploadFile = File(...), db: Session = Depends(get_db)):
    contents = await file.read()
    records, errors = parse_patient_excel(contents, SOURCE)

    success_count = 0
    skip_count = 0
    for rec in records:
        # 按 username 去重：已存在则只补一条 Encounter
        existing = db.query(User).filter(User.username == rec["username"]).first()
        if existing:
            # 补一条门诊就诊记录
            enc = Encounter(
                user_id=existing.id,
                encounter_type=SOURCE,
                encounter_date=rec.get("diagnosis_date") or datetime.now(),
                summary=f"导入门诊记录",
            )
            db.add(enc)
            skip_count += 1
            continue

        user = User(
            username=rec["username"],
            name=rec["name"],
            gender=rec["gender"],
            age=rec["age"],
            phone=rec["phone"],
            disease_type=rec["disease_type"],
            diagnosis_date=rec["diagnosis_date"],
        )
        db.add(user)
        db.flush()

        # 创建就诊记录
        enc = Encounter(
            user_id=user.id,
            encounter_type=SOURCE,
            encounter_date=rec.get("diagnosis_date") or datetime.now(),
            summary=f"导入门诊患者",
        )
        db.add(enc)

        # 自动建档
        profile = PatientProfile(
            user_id=user.id,
            source_encounter_id=None,  # flush 后再回填
        )
        db.add(profile)

        success_count += 1

    db.commit()

    return {
        "data": {
            "success": success_count,
            "skip": skip_count,
            "errors": errors,
            "total_rows": success_count + skip_count + len(errors),
        }
    }


@router.get("/template")
def download_template():
    buf = generate_import_template(SOURCE)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=outpatient_template.xlsx"},
    )
