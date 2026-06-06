"""随访追踪 API — FollowUpTrace.vue"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional

from ..database.base import get_db
from ..models.user import User
from ..models.follow_up import FollowUpRecord
from ..models.call_log import CallLog
from ..models.health_data import HealthData

router = APIRouter(prefix="/api/followup-trace", tags=["随访追踪"])


@router.get("/search")
def search_patient(keyword: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """按姓名/手机号搜索患者"""
    kw = f"%{keyword}%"
    users = (
        db.query(User)
        .filter(or_(User.name.ilike(kw), User.phone.ilike(kw)))
        .limit(20)
        .all()
    )
    return [
        {
            "id": u.id,
            "name": u.name,
            "gender": u.gender,
            "age": u.age,
            "phone": u.phone,
        }
        for u in users
    ]


@router.get("/patient/{user_id}")
def patient_info(user_id: int, db: Session = Depends(get_db)):
    """患者基本信息"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    # 获取档案信息
    from ..models.patient_profile import PatientProfile
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()

    return {
        "id": user.id,
        "name": user.name,
        "gender": user.gender,
        "age": user.age,
        "phone": user.phone,
        "disease_type": user.disease_type if hasattr(user, "disease_type") else None,
        "diagnosis_date": profile.diagnosis_date.strftime("%Y-%m-%d") if profile and profile.diagnosis_date else None,
        "management_level": profile.management_level if profile and hasattr(profile, "management_level") else None,
    }


@router.get("/timeline/{user_id}")
def patient_timeline(
    user_id: int,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """患者随访时间线（合并 follow_up_records + call_logs + health_data）"""
    events = []

    # 1. 随访记录
    records = (
        db.query(FollowUpRecord)
        .filter(FollowUpRecord.user_id == user_id)
        .order_by(FollowUpRecord.visit_date.desc())
        .limit(limit)
        .all()
    )
    for r in records:
        visit_type_map = {
            "scheduled": "门诊",
            "phone": "电话",
            "home": "上门",
            "online": "在线",
        }
        events.append({
            "date": r.visit_date.strftime("%Y-%m-%d") if r.visit_date else "",
            "type": visit_type_map.get(r.visit_type, r.visit_type or "门诊"),
            "operator": r.visitor or "",
            "vitals": r.vital_signs or {},
            "notes": r.notes or r.ai_suggestion or "",
            "source": "followup",
        })

    # 2. 通话记录
    calls = (
        db.query(CallLog)
        .filter(CallLog.patient_id == user_id)
        .order_by(CallLog.call_time.desc())
        .limit(limit)
        .all()
    )
    for c in calls:
        dur_str = ""
        if c.duration:
            m = c.duration // 60
            s = c.duration % 60
            dur_str = f"{m}分{s}秒"
        events.append({
            "date": c.call_time.strftime("%Y-%m-%d") if c.call_time else "",
            "type": "电话",
            "operator": c.operator_name or "",
            "vitals": {},
            "notes": f"[{c.status}] {dur_str} {c.remark or ''}".strip(),
            "source": "call",
        })

    # 3. 健康数据关键记录（最近几条）
    health_records = (
        db.query(HealthData)
        .filter(HealthData.user_id == user_id)
        .order_by(HealthData.recorded_at.desc())
        .limit(10)
        .all()
    )
    for h in health_records:
        events.append({
            "date": h.recorded_at.strftime("%Y-%m-%d") if h.recorded_at else "",
            "type": "数据",
            "operator": "系统",
            "vitals": {h.measurement_type: f"{h.value} {h.unit or ''}"},
            "notes": h.notes or "",
            "source": "health_data",
        })

    # 按日期倒序排列
    events.sort(key=lambda x: x["date"], reverse=True)
    return {"data": events[:limit]}
