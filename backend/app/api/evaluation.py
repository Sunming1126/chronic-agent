"""效果评估API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date, timedelta

from ..database.base import get_db
from ..models import BloodGlucose, BloodPressure, User, MedicationLog
from ..models.evaluation import ControlRateRecord, Complication
from ..models.patient_profile import PatientProfile
from ..models.follow_up import FollowUpPlan

router = APIRouter(prefix="/api/evaluation", tags=["效果评估"])


# --- Pydantic 模型 ---

class ControlRateRequest(BaseModel):
    period_type: str = "monthly"  # weekly / monthly / quarterly
    period_days: Optional[int] = None

class ComplicationCreate(BaseModel):
    user_id: int
    complication_type: str
    name: str
    diagnosed_date: Optional[date] = None
    severity: Optional[str] = None
    status: str = "active"
    notes: Optional[str] = None


# --- 辅助函数 ---

def _control_rate_to_dict(r: ControlRateRecord) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "period_type": r.period_type,
        "period_start": str(r.period_start) if r.period_start else None,
        "period_end": str(r.period_end) if r.period_end else None,
        "glucose_control": r.glucose_control,
        "bp_control": r.bp_control,
        "hba1c_estimate": r.hba1c_estimate,
        "weight_change": r.weight_change,
        "medication_adherence": r.medication_adherence,
        "exercise_compliance": r.exercise_compliance,
        "overall_score": r.overall_score,
        "trend": r.trend,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }

def _complication_to_dict(c: Complication) -> dict:
    return {
        "id": c.id,
        "user_id": c.user_id,
        "complication_type": c.complication_type,
        "name": c.name,
        "diagnosed_date": str(c.diagnosed_date) if c.diagnosed_date else None,
        "severity": c.severity,
        "status": c.status,
        "notes": c.notes,
        "created_at": c.created_at.strftime("%Y-%m-%d %H:%M:%S") if c.created_at else None,
    }


# --- API 路由 ---

@router.post("/control-rate/{user_id}")
def generate_control_rate(user_id: int, data: Optional[ControlRateRequest] = None, db: Session = Depends(get_db)):
    """生成达标率记录"""
    if data is None:
        data = ControlRateRequest()
    period_days_map = {"weekly": 7, "monthly": 30, "quarterly": 90}
    days = data.period_days or period_days_map.get(data.period_type, 30)
    period_end = date.today()
    period_start = period_end - timedelta(days=days)
    start_dt = datetime.combine(period_start, datetime.min.time())

    # 血糖达标率 (空腹 < 7.0 为达标)
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_dt)
    ).all()
    fasting_records = [r for r in glucose_records if r.measurement_type and r.measurement_type.value == "fasting"]
    glucose_total = len(fasting_records)
    glucose_in_target = sum(1 for r in fasting_records if r.value < 7.0)
    glucose_rate = round(glucose_in_target / glucose_total * 100, 1) if glucose_total > 0 else 0

    # 血压达标率 (< 140/90 为达标)
    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_dt)
    ).all()
    bp_total = len(bp_records)
    bp_in_target = sum(1 for r in bp_records if r.systolic < 140 and r.diastolic < 90)
    bp_rate = round(bp_in_target / bp_total * 100, 1) if bp_total > 0 else 0

    # 用药依从性 (taken / total)
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_dt)
    ).all()
    med_total = len(med_logs)
    med_taken = sum(1 for l in med_logs if l.status == "taken")
    med_adherence = round(med_taken / med_total * 100, 1) if med_total > 0 else 0

    # 综合评分 = 血糖达标率*0.3 + 血压达标率*0.3 + 用药依从性*0.4
    overall_score = round(glucose_rate * 0.3 + bp_rate * 0.3 + med_adherence * 0.4, 1)

    # 趋势判断
    last_record = db.query(ControlRateRecord).filter(
        ControlRateRecord.user_id == user_id
    ).order_by(desc(ControlRateRecord.created_at)).first()

    trend = "stable"
    if last_record and last_record.overall_score is not None:
        diff = overall_score - last_record.overall_score
        if diff > 5:
            trend = "improving"
        elif diff < -5:
            trend = "declining"

    record = ControlRateRecord(
        user_id=user_id,
        period_type=data.period_type,
        period_start=period_start,
        period_end=period_end,
        glucose_control={"total": glucose_total, "in_target": glucose_in_target, "rate": glucose_rate},
        bp_control={"total": bp_total, "in_target": bp_in_target, "rate": bp_rate},
        medication_adherence=med_adherence,
        overall_score=overall_score,
        trend=trend,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"success": True, "data": _control_rate_to_dict(record)}


@router.get("/control-rate/{user_id}")
def get_control_rate_history(user_id: int, limit: int = 12, db: Session = Depends(get_db)):
    """获取达标率历史记录"""
    records = db.query(ControlRateRecord).filter(
        ControlRateRecord.user_id == user_id
    ).order_by(desc(ControlRateRecord.created_at)).limit(limit).all()
    return {"data": [_control_rate_to_dict(r) for r in records]}


@router.post("/complication")
def add_complication(data: ComplicationCreate, db: Session = Depends(get_db)):
    """添加并发症记录"""
    complication = Complication(
        user_id=data.user_id,
        complication_type=data.complication_type,
        name=data.name,
        diagnosed_date=data.diagnosed_date,
        severity=data.severity,
        status=data.status,
        notes=data.notes,
    )
    db.add(complication)
    db.commit()
    db.refresh(complication)
    return {"success": True, "data": _complication_to_dict(complication)}


@router.get("/complication/{user_id}")
def get_complications(user_id: int, db: Session = Depends(get_db)):
    """获取并发症列表"""
    complications = db.query(Complication).filter(
        Complication.user_id == user_id
    ).order_by(desc(Complication.created_at)).all()
    return {"data": [_complication_to_dict(c) for c in complications]}


@router.get("/population")
def get_population_stats(db: Session = Depends(get_db)):
    """群体统计数据"""
    # 1. Disease distribution — count patients by disease type from PatientProfile.diseases JSON
    profiles = db.query(PatientProfile).all()
    disease_distribution: dict[str, int] = {}
    risk_level_distribution: dict[str, int] = {}
    total_patients = len(profiles)

    for profile in profiles:
        # Count diseases
        diseases = profile.diseases or []
        if isinstance(diseases, list):
            for disease in diseases:
                disease_distribution[disease] = disease_distribution.get(disease, 0) + 1

        # Count risk levels
        risk = profile.risk_level or "unknown"
        risk_level_distribution[risk] = risk_level_distribution.get(risk, 0) + 1

    # 2. Control rates by disease — for each disease type, calculate aggregate control rates
    #    glucose_control: patients whose latest ControlRateRecord glucose_control.rate >= 50
    #    bp_control: patients whose latest ControlRateRecord bp_control.rate >= 60
    control_rates: dict[str, dict] = {}
    for disease, count in disease_distribution.items():
        # Find all user_ids that have this disease
        disease_user_ids = [
            p.user_id for p in profiles
            if isinstance(p.diseases, list) and disease in p.diseases
        ]
        glucose_controlled = 0
        bp_controlled = 0
        evaluated = 0
        for uid in disease_user_ids:
            latest = db.query(ControlRateRecord).filter(
                ControlRateRecord.user_id == uid
            ).order_by(desc(ControlRateRecord.created_at)).first()
            if latest:
                evaluated += 1
                glucose = latest.glucose_control or {}
                if glucose.get("rate", 0) >= 50:
                    glucose_controlled += 1
                bp = latest.bp_control or {}
                if bp.get("rate", 0) >= 60:
                    bp_controlled += 1

        control_rates[disease] = {
            "total": count,
            "evaluated": evaluated,
            "glucose_control_rate": round(glucose_controlled / evaluated * 100, 1) if evaluated > 0 else 0,
            "bp_control_rate": round(bp_controlled / evaluated * 100, 1) if evaluated > 0 else 0,
        }

    # 3. Follow-up completion rate
    active_plans = db.query(FollowUpPlan).filter(FollowUpPlan.status == "active").all()
    total_plans = len(active_plans)
    completed_plans = sum(
        1 for p in active_plans
        if p.total_visits and p.total_visits > 0 and p.completed_visits >= p.total_visits
    )
    overdue_plans = sum(
        1 for p in active_plans
        if p.next_follow_date and p.next_follow_date < date.today()
    )
    follow_up_stats = {
        "total_plans": total_plans,
        "completed_plans": completed_plans,
        "completion_rate": round(completed_plans / total_plans * 100, 1) if total_plans > 0 else 0,
        "overdue_plans": overdue_plans,
        "overdue_rate": round(overdue_plans / total_plans * 100, 1) if total_plans > 0 else 0,
    }

    # 4. Complication distribution — count active complications by complication_type
    active_complications = db.query(Complication).filter(Complication.status == "active").all()
    complication_distribution: dict[str, int] = {}
    for comp in active_complications:
        ctype = comp.complication_type or "unknown"
        complication_distribution[ctype] = complication_distribution.get(ctype, 0) + 1

    # 5. Overall control rates (aggregated across all patients)
    all_user_ids = [p.user_id for p in profiles]
    total_glucose_controlled = 0
    total_bp_controlled = 0
    total_evaluated = 0
    for uid in all_user_ids:
        latest = db.query(ControlRateRecord).filter(
            ControlRateRecord.user_id == uid
        ).order_by(desc(ControlRateRecord.created_at)).first()
        if latest:
            total_evaluated += 1
            glucose = latest.glucose_control or {}
            if glucose.get("rate", 0) >= 50:
                total_glucose_controlled += 1
            bp = latest.bp_control or {}
            if bp.get("rate", 0) >= 60:
                total_bp_controlled += 1

    return {
        "data": {
            "disease_distribution": disease_distribution,
            "control_rates": control_rates,
            "follow_up_stats": follow_up_stats,
            "complication_distribution": complication_distribution,
            "risk_level_distribution": risk_level_distribution,
            "total_patients": total_patients,
            "overall_glucose_control_rate": round(total_glucose_controlled / total_evaluated * 100, 1) if total_evaluated > 0 else 0,
            "overall_bp_control_rate": round(total_bp_controlled / total_evaluated * 100, 1) if total_evaluated > 0 else 0,
        }
    }


@router.get("/ranking")
def get_patient_ranking(limit: int = 20, db: Session = Depends(get_db)):
    """患者管理效果排名"""
    from sqlalchemy.orm import aliased

    # Subquery: latest ControlRateRecord id per user
    latest_subq = (
        db.query(
            ControlRateRecord.user_id,
            func.max(ControlRateRecord.id).label("max_id"),
        )
        .group_by(ControlRateRecord.user_id)
        .subquery()
    )

    # Join latest record with User and PatientProfile
    rows = (
        db.query(ControlRateRecord, User.name, PatientProfile.diseases)
        .join(latest_subq, ControlRateRecord.id == latest_subq.c.max_id)
        .join(User, User.id == ControlRateRecord.user_id)
        .outerjoin(PatientProfile, PatientProfile.user_id == ControlRateRecord.user_id)
        .order_by(desc(ControlRateRecord.overall_score))
        .limit(limit)
        .all()
    )

    result = []
    for idx, (record, name, diseases) in enumerate(rows, start=1):
        glucose = record.glucose_control or {}
        bp = record.bp_control or {}
        result.append({
            "rank": idx,
            "user_id": record.user_id,
            "name": name,
            "diseases": diseases if isinstance(diseases, list) else [],
            "overall_score": record.overall_score or 0,
            "glucose_rate": glucose.get("rate", 0),
            "bp_rate": bp.get("rate", 0),
            "medication_adherence": record.medication_adherence or 0,
            "trend": record.trend or "stable",
        })

    return {"data": result}


@router.get("/trend/{user_id}")
def get_control_rate_trend(user_id: int, limit: int = 12, db: Session = Depends(get_db)):
    """获取控制率趋势数据"""
    records = (
        db.query(ControlRateRecord)
        .filter(ControlRateRecord.user_id == user_id)
        .order_by(ControlRateRecord.period_end.asc())
        .limit(limit)
        .all()
    )

    data = []
    for r in records:
        glucose = r.glucose_control or {}
        bp = r.bp_control or {}
        data.append({
            "period_end": str(r.period_end) if r.period_end else None,
            "overall_score": r.overall_score or 0,
            "glucose_rate": glucose.get("rate", 0),
            "bp_rate": bp.get("rate", 0),
            "medication_adherence": r.medication_adherence or 0,
        })

    return {"data": data}


@router.get("/kpi")
def get_management_kpi(db: Session = Depends(get_db)):
    """管理质量KPI指标"""
    users = db.query(User).all()
    if not users:
        return {"data": {"total_patients": 0, "message": "暂无患者数据"}}

    glucose_control_count = 0
    bp_control_count = 0
    med_adherence_count = 0
    total_complications = 0
    score_sum = 0
    evaluated_count = 0

    for user in users:
        latest = db.query(ControlRateRecord).filter(
            ControlRateRecord.user_id == user.id
        ).order_by(desc(ControlRateRecord.created_at)).first()

        if latest:
            evaluated_count += 1
            score_sum += latest.overall_score or 0

            glucose = latest.glucose_control or {}
            if glucose.get("rate", 0) >= 50:
                glucose_control_count += 1

            bp = latest.bp_control or {}
            if bp.get("rate", 0) >= 60:
                bp_control_count += 1

            if (latest.medication_adherence or 0) >= 80:
                med_adherence_count += 1

        comp_count = db.query(Complication).filter(
            Complication.user_id == user.id, Complication.status == "active"
        ).count()
        total_complications += comp_count

    total = len(users)
    return {
        "data": {
            "total_patients": total,
            "evaluated_patients": evaluated_count,
            "glucose_control_rate": round(glucose_control_count / evaluated_count * 100, 1) if evaluated_count > 0 else 0,
            "bp_control_rate": round(bp_control_count / evaluated_count * 100, 1) if evaluated_count > 0 else 0,
            "medication_adherence_rate": round(med_adherence_count / evaluated_count * 100, 1) if evaluated_count > 0 else 0,
            "total_complications": total_complications,
            "avg_score": round(score_sum / evaluated_count, 1) if evaluated_count > 0 else 0,
        }
    }
