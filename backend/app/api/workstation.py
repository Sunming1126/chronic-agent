"""健康管理综合工作台 — 聚合 API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, func
from datetime import datetime, timedelta, date

from ..database.base import get_db
from ..models.user import User
from ..models.patient_profile import (
    PatientProfile, PatientLifestyle, PatientLabBaseline,
)
from ..models.health_data import BloodGlucose, BloodPressure, Weight
from ..models.medication import MedicationLog
from ..models.alert import Alert
from ..models.evaluation import ControlRateRecord, Complication
from ..models.follow_up import FollowUpPlan, FollowUpRecord
from ..models.intervention import InterventionPlan

router = APIRouter(prefix="/api/workstation", tags=["健康管理工作台"])


@router.get("/{user_id}")
def get_workstation_data(user_id: int, db: Session = Depends(get_db)):
    """聚合该患者的所有工作台数据（一次请求）"""

    # ── 验证患者存在 ──
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    profile = db.query(PatientProfile).filter(
        PatientProfile.user_id == user_id
    ).first()

    now = datetime.now()
    seven_days_ago = now - timedelta(days=7)
    thirty_days_ago = now - timedelta(days=30)

    # ════════════════════════════════════════════
    # 1. 档案摘要 (profile_summary)
    # ════════════════════════════════════════════
    completed_steps = []
    if profile and profile.completed_steps and isinstance(profile.completed_steps, list):
        completed_steps = profile.completed_steps

    enrollment_days = 0
    if profile and profile.enrollment_date:
        enrollment_days = (date.today() - profile.enrollment_date).days

    # 生活方式
    lifestyle_data = None
    if profile and profile.lifestyle:
        ls = profile.lifestyle
        lifestyle_data = {
            "smoking": ls.smoking_status or "unknown",
            "drinking": ls.drinking_status or "unknown",
            "exercise": ls.exercise_frequency or "unknown",
            "diet": ls.diet_taste or "unknown",
            "sleep": ls.sleep_quality or "unknown",
        }

    # 实验室基线
    lab_data = None
    if profile and profile.lab_baseline:
        lb = profile.lab_baseline
        lab_data = {
            "hba1c": lb.hba1c,
            "fpg": lb.fpg,
            "ldl_c": lb.ldl_c,
            "hdl_c": lb.hdl_c,
            "tc": lb.tc,
            "tg": lb.tg,
            "egfr": lb.egfr,
            "creatinine": lb.creatinine,
            "uacr": lb.uacr,
        }

    profile_summary = {
        "completed_steps": len(completed_steps),
        "total_steps": 8,
        "diseases": profile.diseases if profile else [],
        "management_level": profile.management_level if profile else None,
        "enrollment_days": enrollment_days,
        "basic_info": {
            "id_card_no": profile.id_card_no if profile else None,
            "ethnicity": profile.ethnicity if profile else None,
            "occupation": profile.occupation if profile else None,
            "marital_status": profile.marital_status if profile else None,
            "insurance_type": profile.insurance_type if profile else None,
            "home_address": profile.home_address if profile else None,
            "emergency_contact": profile.emergency_contact if profile else None,
            "emergency_phone": profile.emergency_contact_phone if profile else None,
        },
        "diagnosis": {
            "diabetes_type": profile.diabetes_type if profile else None,
            "hypertension_grade": profile.hypertension_grade if profile else None,
            "diagnosis_date": str(profile.diagnosis_date) if profile and profile.diagnosis_date else None,
            "diagnosis_hospital": profile.diagnosis_hospital if profile else None,
            "initial_indicators": profile.initial_indicators if profile else None,
        },
        "lifestyle": lifestyle_data,
        "lab_baseline": lab_data,
    }

    # ════════════════════════════════════════════
    # 2. 最新生命体征 (latest_vitals)
    # ════════════════════════════════════════════
    latest_glucose = db.query(BloodGlucose).filter(
        BloodGlucose.user_id == user_id
    ).order_by(desc(BloodGlucose.measured_at)).first()

    latest_bp = db.query(BloodPressure).filter(
        BloodPressure.user_id == user_id
    ).order_by(desc(BloodPressure.measured_at)).first()

    latest_weight = db.query(Weight).filter(
        Weight.user_id == user_id
    ).order_by(desc(Weight.measured_at)).first()

    # 用药依从性 (7天)
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= seven_days_ago)
    ).all()
    med_total = len(med_logs)
    med_taken = sum(1 for l in med_logs if l.status == "taken")
    med_adherence = round(med_taken / med_total * 100, 1) if med_total > 0 else 100

    # 前一条血糖（用于趋势箭头）
    prev_glucose = None
    if latest_glucose:
        prev_glucose = db.query(BloodGlucose).filter(
            and_(
                BloodGlucose.user_id == user_id,
                BloodGlucose.id < latest_glucose.id,
            )
        ).order_by(desc(BloodGlucose.measured_at)).first()

    glucose_trend = "stable"
    if latest_glucose and prev_glucose:
        diff = latest_glucose.value - prev_glucose.value
        if diff > 0.5:
            glucose_trend = "up"
        elif diff < -0.5:
            glucose_trend = "down"

    latest_vitals = {
        "glucose": {
            "value": latest_glucose.value if latest_glucose else None,
            "time": latest_glucose.measured_at.strftime("%m-%d %H:%M") if latest_glucose else None,
            "trend": glucose_trend,
        },
        "blood_pressure": {
            "systolic": latest_bp.systolic if latest_bp else None,
            "diastolic": latest_bp.diastolic if latest_bp else None,
            "heart_rate": latest_bp.heart_rate if latest_bp else None,
            "time": latest_bp.measured_at.strftime("%m-%d %H:%M") if latest_bp else None,
        },
        "weight": {
            "value": latest_weight.value if latest_weight else None,
            "bmi": latest_weight.bmi if latest_weight else None,
        },
        "medication_adherence": med_adherence,
    }

    # ════════════════════════════════════════════
    # 3. 图表数据 (health_charts) — 7天
    # ════════════════════════════════════════════
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= seven_days_ago)
    ).order_by(BloodGlucose.measured_at).all()

    glucose_chart = [{
        "date": r.measured_at.strftime("%m-%d"),
        "time": r.measured_at.strftime("%H:%M"),
        "value": r.value,
        "type": r.measurement_type.value if r.measurement_type else "random",
    } for r in glucose_records]

    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= seven_days_ago)
    ).order_by(BloodPressure.measured_at).all()

    bp_chart = [{
        "date": r.measured_at.strftime("%m-%d"),
        "systolic": r.systolic,
        "diastolic": r.diastolic,
        "heart_rate": r.heart_rate,
    } for r in bp_records]

    weight_records = db.query(Weight).filter(
        and_(Weight.user_id == user_id, Weight.measured_at >= seven_days_ago)
    ).order_by(Weight.measured_at).all()

    weight_chart = [{
        "date": r.measured_at.strftime("%m-%d"),
        "value": r.value,
        "bmi": r.bmi,
    } for r in weight_records]

    health_charts = {
        "glucose_chart": glucose_chart,
        "bp_chart": bp_chart,
        "weight_chart": weight_chart,
    }

    # ════════════════════════════════════════════
    # 4. 预警数据 (alerts)
    # ════════════════════════════════════════════
    alert_list = db.query(Alert).filter(
        Alert.user_id == user_id
    ).order_by(desc(Alert.created_at)).limit(50).all()

    unread_count = sum(1 for a in alert_list if not a.is_read)
    handled_count = sum(1 for a in alert_list if a.is_handled)
    total_alerts = len(alert_list)

    # 本周新增
    week_start = now - timedelta(days=now.weekday())
    week_new = sum(
        1 for a in alert_list
        if a.created_at and a.created_at >= week_start.replace(hour=0, minute=0, second=0)
    )

    # 平均处理时长 (小时) — 仅已处理的
    avg_handle_hours = 0
    handled_alerts = [a for a in alert_list if a.is_handled and a.created_at]
    if handled_alerts:
        # 用 created_at 到 updated_at 估算 (Alert 模型没有 handled_at)
        total_hours = 0
        count_h = 0
        for a in handled_alerts:
            if hasattr(a, 'updated_at') and a.updated_at and a.created_at:
                delta = (a.updated_at - a.created_at).total_seconds() / 3600
                total_hours += delta
                count_h += 1
        avg_handle_hours = round(total_hours / count_h, 1) if count_h > 0 else 0

    alerts_data = {
        "items": [{
            "id": a.id,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "title": a.title,
            "message": a.message,
            "trigger_value": a.trigger_value,
            "threshold": a.threshold,
            "is_read": a.is_read,
            "is_handled": a.is_handled,
            "handled_by": a.handled_by,
            "handled_note": a.handled_note,
            "created_at": a.created_at.strftime("%Y-%m-%d %H:%M") if a.created_at else None,
        } for a in alert_list],
        "unread_count": unread_count,
        "stats": {
            "total": total_alerts,
            "handled": handled_count,
            "week_new": week_new,
            "avg_handle_hours": avg_handle_hours,
        },
    }

    # ════════════════════════════════════════════
    # 5. 评估数据 (evaluation)
    # ════════════════════════════════════════════

    # 最新达标率记录
    latest_control = db.query(ControlRateRecord).filter(
        ControlRateRecord.user_id == user_id
    ).order_by(desc(ControlRateRecord.created_at)).first()

    glucose_rate = 0
    bp_rate = 0
    med_rate = 0
    overall_score = 0
    if latest_control:
        gc = latest_control.glucose_control or {}
        bc = latest_control.bp_control or {}
        glucose_rate = gc.get("rate", 0)
        bp_rate = bc.get("rate", 0)
        med_rate = latest_control.medication_adherence or 0
        overall_score = latest_control.overall_score or 0

    # 达标率趋势 (最近12期)
    control_trend = db.query(ControlRateRecord).filter(
        ControlRateRecord.user_id == user_id
    ).order_by(ControlRateRecord.period_end.asc()).limit(12).all()

    trend_data = []
    for r in control_trend:
        gc = r.glucose_control or {}
        bc = r.bp_control or {}
        trend_data.append({
            "period_end": str(r.period_end) if r.period_end else None,
            "overall_score": r.overall_score or 0,
            "glucose_rate": gc.get("rate", 0),
            "bp_rate": bc.get("rate", 0),
            "medication_adherence": r.medication_adherence or 0,
        })

    # 并发症
    complications = db.query(Complication).filter(
        Complication.user_id == user_id
    ).order_by(desc(Complication.created_at)).all()

    complications_data = [{
        "id": c.id,
        "name": c.name,
        "complication_type": c.complication_type,
        "severity": c.severity,
        "status": c.status,
        "diagnosed_date": str(c.diagnosed_date) if c.diagnosed_date else None,
    } for c in complications]

    # 风险评估 (简化版 — 复用 dashboard 逻辑)
    glucose_30d = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= thirty_days_ago)
    ).all()
    bp_30d = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= thirty_days_ago)
    ).all()

    risk_dimensions = {
        "glucose": _score_glucose(glucose_30d),
        "blood_pressure": _score_bp(bp_30d),
        "bmi": _score_bmi(db, user_id),
        "medication": _score_med(med_taken, med_total),
        "complications": min(100, max(20, 100 - len(complications) * 15)),
        "followup": 80,  # 默认
        "lifestyle": 70,  # 默认
    }

    evaluation_data = {
        "control_rates": {
            "glucose_rate": glucose_rate,
            "bp_rate": bp_rate,
            "medication_adherence": med_rate,
            "overall_score": overall_score,
        },
        "trend": trend_data,
        "complications": complications_data,
        "risk_assessment": risk_dimensions,
    }

    # ════════════════════════════════════════════
    # 6. 最近随访记录 (recent_followups)
    # ════════════════════════════════════════════
    followup_records = db.query(FollowUpRecord).filter(
        FollowUpRecord.user_id == user_id
    ).order_by(desc(FollowUpRecord.visit_date)).limit(5).all()

    recent_followups = [{
        "id": r.id,
        "visit_date": r.visit_date.strftime("%Y-%m-%d") if r.visit_date else None,
        "visit_type": r.visit_type,
        "visitor": r.visitor,
        "assessment": r.assessment,
    } for r in followup_records]

    # ════════════════════════════════════════════
    # 7. 活跃干预方案 (active_interventions)
    # ════════════════════════════════════════════
    interventions = db.query(InterventionPlan).filter(
        and_(InterventionPlan.user_id == user_id, InterventionPlan.status == "active")
    ).order_by(desc(InterventionPlan.created_at)).limit(5).all()

    active_interventions = [{
        "id": p.id,
        "title": p.title,
        "plan_type": p.plan_type,
        "role": p.role,
        "status": p.status,
        "start_date": str(p.start_date) if p.start_date else None,
    } for p in interventions]

    return {
        "data": {
            "profile_summary": profile_summary,
            "latest_vitals": latest_vitals,
            "health_charts": health_charts,
            "alerts": alerts_data,
            "evaluation": evaluation_data,
            "recent_followups": recent_followups,
            "active_interventions": active_interventions,
        }
    }


# ── 风险评分辅助函数 ──

def _score_glucose(records) -> int:
    if not records:
        return 80
    avg = sum(r.value for r in records) / len(records)
    if avg <= 7.0:
        return 90
    if avg <= 8.5:
        return 70
    if avg <= 10.0:
        return 50
    return 30


def _score_bp(records) -> int:
    if not records:
        return 80
    avg_sys = sum(r.systolic for r in records) / len(records)
    if avg_sys < 130:
        return 90
    if avg_sys < 140:
        return 70
    return 40


def _score_bmi(db: Session, user_id: int) -> int:
    w = db.query(Weight).filter(
        Weight.user_id == user_id
    ).order_by(desc(Weight.measured_at)).first()
    if not w or not w.bmi:
        return 80
    bmi = w.bmi
    if 18.5 <= bmi < 24:
        return 90
    if 24 <= bmi < 28:
        return 65
    return 40


def _score_med(taken: int, total: int) -> int:
    if total == 0:
        return 80
    rate = taken / total * 100
    if rate >= 90:
        return 90
    if rate >= 70:
        return 60
    return 30
