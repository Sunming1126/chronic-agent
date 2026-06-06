"""随访工作站 API — 统一随访工作台"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime, timedelta

from ..database.base import get_db
from ..models.followup_task import FollowUpTaskItem
from ..models.follow_up import FollowUpPlan, FollowUpRecord
from ..models.user import User
from ..models.encounter import Encounter
from ..models.call_log import CallLog
from ..models.voice_call import VoiceCallSession

router = APIRouter(prefix="/api/followup-workstation", tags=["随访工作站"])


def _get_patient_encounter_type(db: Session, patient_id: int) -> str:
    """获取患者最近一次就诊的类型"""
    enc = (
        db.query(Encounter.encounter_type)
        .filter(Encounter.user_id == patient_id)
        .order_by(desc(Encounter.encounter_date))
        .first()
    )
    return enc[0] if enc else ""


# ==================== Schemas ====================

class CompleteFollowUp(BaseModel):
    task_item_id: int
    visit_type: str = "phone"
    visitor: Optional[str] = None
    vital_signs: Optional[dict] = None
    symptoms: Optional[dict] = None
    lifestyle: Optional[dict] = None
    medication_review: Optional[dict] = None
    assessment: Optional[str] = None
    notes: Optional[str] = None
    call_log_id: Optional[int] = None
    voice_session_id: Optional[int] = None


# ==================== API 端点 ====================

@router.get("/tasks")
def workstation_tasks(
    status: Optional[str] = Query(None),
    follow_type: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    encounter_type: Optional[str] = Query(None, description="就诊类型: outpatient/inpatient/exam"),
    date_start: Optional[date] = Query(None, description="起始日期"),
    date_end: Optional[date] = Query(None, description="结束日期"),
    db: Session = Depends(get_db),
):
    """随访任务列表（支持日期范围筛选，默认展示所有待处理+近7天已完成）"""
    q = (
        db.query(FollowUpTaskItem, User)
        .outerjoin(User, FollowUpTaskItem.patient_id == User.id)
    )

    if date_start:
        q = q.filter(FollowUpTaskItem.scheduled_date >= date_start)
    if date_end:
        q = q.filter(FollowUpTaskItem.scheduled_date <= date_end)
    # 无日期参数时：待处理不限日期 + 已完成只取近7天（避免量太大）
    if not date_start and not date_end and not status:
        q = q.filter(
            (FollowUpTaskItem.status == "待处理") |
            (
                (FollowUpTaskItem.status == "已完成") &
                (FollowUpTaskItem.scheduled_date >= date.today() - timedelta(days=7))
            )
        )

    if status:
        q = q.filter(FollowUpTaskItem.status == status)
    if follow_type:
        q = q.filter(FollowUpTaskItem.follow_type == follow_type)
    if priority:
        q = q.filter(FollowUpTaskItem.priority == priority)
    if keyword:
        q = q.filter(FollowUpTaskItem.patient_name.ilike(f"%{keyword}%"))
    if encounter_type:
        # 通过 Encounter 过滤：任务关联的就诊记录类型，或患者有该类型的就诊记录
        if hasattr(FollowUpTaskItem, 'encounter_id'):
            encounter_user_ids = (
                db.query(Encounter.user_id)
                .filter(Encounter.encounter_type == encounter_type)
                .distinct()
                .subquery()
            )
            q = q.filter(FollowUpTaskItem.patient_id.in_(
                db.query(encounter_user_ids.c.user_id)
            ))

    priority_order = {"高": 0, "中": 1, "低": 2}
    rows = q.order_by(desc(FollowUpTaskItem.scheduled_date), FollowUpTaskItem.scheduled_time).all()
    # 待处理优先，然后按优先级排序
    rows.sort(key=lambda x: (0 if x[0].status == "待处理" else 1, priority_order.get(x[0].priority, 1)))

    result = []
    for task, user in rows:
        result.append({
            "id": task.id,
            "patientName": task.patient_name,
            "patientId": task.patient_id,
            "scheduledDate": str(task.scheduled_date) if task.scheduled_date else "",
            "scheduledTime": task.scheduled_time or "",
            "priority": task.priority,
            "status": task.status,
            "type": task.follow_type or "",
            "disease": user.disease_type.value if user and user.disease_type else "",
            "phone": user.phone if user else "",
            "gender": user.gender if user else "",
            "age": user.age if user else None,
            "riskLevel": "",
            "encounterType": _get_patient_encounter_type(db, task.patient_id) if user else "",
            "planId": task.plan_id,
            "notes": task.notes or "",
        })
    return {"data": result, "total": len(result)}


@router.post("/complete")
def complete_followup(req: CompleteFollowUp, db: Session = Depends(get_db)):
    """一站式完成随访：创建记录 + 标记任务 + 更新计划 + 关联通话"""
    # 1. 查找任务
    task = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.id == req.task_item_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 2. 创建 FollowUpRecord
    record = FollowUpRecord(
        plan_id=task.plan_id,
        user_id=task.patient_id,
        encounter_id=task.encounter_id,
        visit_date=datetime.now(),
        visit_type=req.visit_type,
        visitor=req.visitor or task.assignee_name,
        vital_signs=req.vital_signs,
        symptoms=req.symptoms,
        lifestyle=req.lifestyle,
        medication_review=req.medication_review,
        assessment=req.assessment,
        notes=req.notes,
        task_item_id=task.id,
        call_log_id=req.call_log_id,
    )
    db.add(record)
    db.flush()

    # 3. 标记任务完成，回填 record_id
    task.status = "已完成"
    task.completed_at = datetime.now()
    task.record_id = record.id
    if req.notes:
        task.notes = req.notes

    # 4. 更新关联计划进度 & 自动生成下一次任务
    if task.plan_id:
        plan = db.query(FollowUpPlan).filter(FollowUpPlan.id == task.plan_id).first()
        if plan:
            plan.completed_visits = (plan.completed_visits or 0) + 1
            # 根据频率推算下次随访日期
            freq_days = {"weekly": 7, "biweekly": 14, "monthly": 30, "quarterly": 90}
            delta = freq_days.get(plan.frequency, 30)
            next_date = date.today() + timedelta(days=delta)
            plan.next_follow_date = next_date

            # 自动生成下一条任务到工作台
            if plan.status == "active":
                next_task = FollowUpTaskItem(
                    patient_id=task.patient_id,
                    patient_name=task.patient_name,
                    scheduled_date=next_date,
                    priority=task.priority,
                    status="待处理",
                    follow_type=task.follow_type,
                    plan_id=plan.id,
                    config_id=task.config_id,
                )
                db.add(next_task)

    # 5. 关联 VoiceCallSession（如有）
    if req.voice_session_id:
        voice_session = db.query(VoiceCallSession).filter(
            VoiceCallSession.id == req.voice_session_id
        ).first()
        if voice_session:
            voice_session.follow_up_record_id = record.id

    db.commit()

    return {
        "data": {
            "record_id": record.id,
            "task_item_id": task.id,
            "message": "随访已完成",
        }
    }


@router.get("/patient-context/{patient_id}")
def patient_context(patient_id: int, db: Session = Depends(get_db)):
    """获取患者上下文信息（基本信息 + 最近随访 + 活跃计划 + 通话记录）"""
    user = db.query(User).filter(User.id == patient_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    # 患者基本信息
    patient_info = {
        "id": user.id,
        "name": user.name,
        "age": user.age,
        "gender": user.gender,
        "phone": user.phone,
        "diseaseType": user.disease_type.value if user.disease_type else "",
    }

    # 风险等级 + 管理医生 + 详细档案（从 PatientProfile）
    profile_info = {}
    try:
        from ..models.patient_profile import PatientProfile
        profile = db.query(PatientProfile).filter(PatientProfile.user_id == patient_id).first()
        if profile:
            patient_info["riskLevel"] = getattr(profile, "risk_level", None) or ""
            profile_info = {
                "managingDoctor": getattr(profile, "managing_doctor", None) or "",
                "diagnosisDate": str(profile.diagnosis_date) if getattr(profile, "diagnosis_date", None) else "",
                "insuranceType": getattr(profile, "insurance_type", None) or "",
                "allergyHistory": getattr(profile, "allergy_history", None) or "",
                "diabetesType": getattr(profile, "diabetes_type", None) or "",
                "hypertensionGrade": getattr(profile, "hypertension_grade", None) or "",
                "bmi": getattr(profile, "bmi", None),
                "weight": getattr(profile, "weight", None),
                "emergencyContact": getattr(profile, "emergency_contact", None) or "",
                "emergencyPhone": getattr(profile, "emergency_contact_phone", None) or "",
                "homeAddress": getattr(profile, "home_address", None) or "",
            }
    except Exception:
        pass

    # 当前用药列表
    medications = []
    try:
        from ..models.medication import Medication
        meds = (
            db.query(Medication)
            .filter(Medication.user_id == patient_id, Medication.is_active == True)
            .all()
        )
        medications = [{
            "id": m.id,
            "name": m.name,
            "dosage": m.dosage or "",
            "frequency": m.frequency or "",
            "purpose": m.purpose or "",
        } for m in meds]
    except Exception:
        pass

    # 最近健康数据（血糖、血压各取最近5条）
    # 注意：不能用 db.query(HealthData, BloodPressure).join(...) 因为 SQLAlchemy 多态继承
    # 会产生双表别名导致交叉匹配 bug，必须直接查子类或用 raw SQL
    recent_health = {"glucose": [], "bloodPressure": []}
    try:
        from ..models.health_data import BloodGlucose, BloodPressure
        # 血糖 — 直接查子类（子类继承了 user_id, measured_at 等字段）
        glucose_records = (
            db.query(BloodGlucose)
            .filter(BloodGlucose.user_id == patient_id)
            .order_by(desc(BloodGlucose.measured_at))
            .limit(5)
            .all()
        )
        for bg in glucose_records:
            recent_health["glucose"].append({
                "value": bg.value,
                "type": bg.measurement_type.value if bg.measurement_type else "",
                "time": bg.measured_at.strftime("%m-%d %H:%M") if bg.measured_at else "",
            })
        # 血压 — 直接查子类
        bp_records = (
            db.query(BloodPressure)
            .filter(BloodPressure.user_id == patient_id)
            .order_by(desc(BloodPressure.measured_at))
            .limit(5)
            .all()
        )
        for bp in bp_records:
            recent_health["bloodPressure"].append({
                "systolic": bp.systolic,
                "diastolic": bp.diastolic,
                "heartRate": bp.heart_rate,
                "time": bp.measured_at.strftime("%m-%d %H:%M") if bp.measured_at else "",
            })
    except Exception:
        pass

    # 最近随访记录（取最近3条而非1条）
    recent_records = (
        db.query(FollowUpRecord)
        .filter(FollowUpRecord.user_id == patient_id)
        .order_by(desc(FollowUpRecord.visit_date))
        .limit(3)
        .all()
    )
    last_followup = None
    followup_history = []
    for i, rec in enumerate(recent_records):
        item = {
            "id": rec.id,
            "visitDate": rec.visit_date.strftime("%Y-%m-%d") if rec.visit_date else "",
            "visitType": rec.visit_type,
            "assessment": rec.assessment,
            "vitalSigns": rec.vital_signs,
            "notes": rec.notes,
            "visitor": rec.visitor or "",
        }
        if i == 0:
            last_followup = item
        followup_history.append(item)

    # 当前活跃计划
    active_plans = (
        db.query(FollowUpPlan)
        .filter(FollowUpPlan.user_id == patient_id, FollowUpPlan.status == "active")
        .order_by(desc(FollowUpPlan.created_at))
        .all()
    )
    plans = [{
        "id": p.id,
        "planName": p.plan_name,
        "diseaseType": p.disease_type,
        "frequency": p.frequency,
        "completedVisits": p.completed_visits or 0,
        "totalVisits": p.total_visits or 0,
        "nextFollowDate": str(p.next_follow_date) if p.next_follow_date else "",
        "riskLevel": p.risk_level or "",
    } for p in active_plans]

    # 最近5条通话记录（含录音会话信息）
    from ..models.voice_call import VoiceCallSession
    recent_calls = (
        db.query(CallLog)
        .filter(CallLog.patient_id == patient_id)
        .order_by(desc(CallLog.call_time))
        .limit(5)
        .all()
    )
    calls = []
    for c in recent_calls:
        voice_sess = db.query(VoiceCallSession).filter(
            VoiceCallSession.call_log_id == c.id
        ).first()
        calls.append({
            "id": c.id,
            "callTime": c.call_time.strftime("%Y-%m-%d %H:%M") if c.call_time else "",
            "duration": c.duration or 0,
            "status": c.status,
            "operatorName": c.operator_name or "",
            "remark": c.remark or "",
            "voiceSessionId": voice_sess.id if voice_sess else None,
            "hasRecording": bool(voice_sess and voice_sess.record_url),
        })

    # 随访完成统计
    from sqlalchemy import func as sqlfunc
    total_followups = db.query(sqlfunc.count(FollowUpRecord.id)).filter(
        FollowUpRecord.user_id == patient_id
    ).scalar() or 0

    return {
        "data": {
            "patient": patient_info,
            "profile": profile_info,
            "lastFollowup": last_followup,
            "followupHistory": followup_history,
            "activePlans": plans,
            "recentCalls": calls,
            "medications": medications,
            "recentHealth": recent_health,
            "stats": {
                "totalFollowups": total_followups,
                "activeMedications": len(medications),
            },
        }
    }


@router.post("/submit")
def submit_followup(req: CompleteFollowUp, db: Session = Depends(get_db)):
    """兼容旧接口 — 直接调用 complete"""
    return complete_followup(req, db)
