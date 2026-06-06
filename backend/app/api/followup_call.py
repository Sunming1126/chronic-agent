"""云呼叫 API — CloudCall.vue"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc, case
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime

from ..database.base import get_db
from ..models.call_log import CallLog
from ..models.user import User

router = APIRouter(prefix="/api/followup-call", tags=["云呼叫"])


class CallLogCreate(BaseModel):
    patient_id: int
    patient_name: Optional[str] = None
    phone: Optional[str] = None
    operator_name: Optional[str] = None
    duration: int = 0
    status: str = "已接通"
    remark: Optional[str] = None
    task_item_id: Optional[int] = None


@router.get("/stats")
def call_stats(db: Session = Depends(get_db)):
    """今日通话统计"""
    today = date.today()
    today_start = datetime(today.year, today.month, today.day)

    total = db.query(CallLog).filter(CallLog.call_time >= today_start).count()
    connected = db.query(CallLog).filter(
        CallLog.call_time >= today_start,
        CallLog.status == "已接通",
    ).count()
    rate = round(connected / total * 100, 1) if total > 0 else 0

    avg_dur = db.query(sqlfunc.avg(CallLog.duration)).filter(
        CallLog.call_time >= today_start,
        CallLog.status == "已接通",
    ).scalar() or 0
    mins = int(avg_dur) // 60
    secs = int(avg_dur) % 60
    avg_str = f"{mins}:{secs:02d}"

    # 待呼叫 = 今日任务中status=待处理且follow_type含"电话"
    from ..models.followup_task import FollowUpTaskItem
    pending = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date == today,
        FollowUpTaskItem.status == "待处理",
        FollowUpTaskItem.follow_type.ilike("%电话%"),
    ).count()

    return {
        "todayCalls": total,
        "connectRate": rate,
        "avgDuration": avg_str,
        "pendingCalls": pending,
    }


@router.get("/history")
def call_history(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """通话记录列表"""
    q = db.query(CallLog)
    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(
            (CallLog.patient_name.ilike(kw)) | (CallLog.phone.ilike(kw))
        )
    if status:
        q = q.filter(CallLog.status == status)

    total = q.count()
    rows = q.order_by(CallLog.call_time.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in rows:
        dur_str = "--"
        if r.duration and r.duration > 0:
            m = r.duration // 60
            s = r.duration % 60
            dur_str = f"{m}:{s:02d}"
        # 手机号脱敏
        phone_masked = r.phone or ""
        if len(phone_masked) >= 7:
            phone_masked = phone_masked[:3] + "****" + phone_masked[-4:]
        items.append({
            "id": r.id,
            "patientName": r.patient_name or "",
            "phone": phone_masked,
            "callTime": r.call_time.strftime("%Y-%m-%d %H:%M") if r.call_time else "",
            "duration": dur_str,
            "status": r.status,
            "remark": r.remark or "",
            "operatorName": r.operator_name or "",
        })
    return {"data": items, "total": total, "page": page, "page_size": page_size}


@router.post("/create")
def create_call(req: CallLogCreate, db: Session = Depends(get_db)):
    """创建通话记录"""
    # 如果没有手机号，尝试从用户信息获取
    phone = req.phone
    patient_name = req.patient_name
    if not phone or not patient_name:
        user = db.query(User).filter(User.id == req.patient_id).first()
        if user:
            phone = phone or user.phone
            patient_name = patient_name or user.name

    log = CallLog(
        task_item_id=req.task_item_id,
        patient_id=req.patient_id,
        patient_name=patient_name,
        phone=phone,
        operator_name=req.operator_name,
        call_time=datetime.now(),
        duration=req.duration,
        status=req.status,
        remark=req.remark,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return {"id": log.id, "message": "通话记录已创建"}


@router.get("/lookup")
def lookup_patient(phone: str = Query(...), db: Session = Depends(get_db)):
    """按手机号查患者"""
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        raise HTTPException(status_code=404, detail="未找到该手机号对应的患者")
    return {
        "id": user.id,
        "name": user.name,
        "phone": user.phone,
        "age": user.age,
        "gender": user.gender,
    }
