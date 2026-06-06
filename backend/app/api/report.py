"""健康报告API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta, date

from ..database.base import get_db
from ..models.health_report import HealthReport
from ..models.health_data import BloodGlucose, BloodPressure, Weight
from ..models.medication import MedicationLog

router = APIRouter(prefix="/api/report", tags=["健康报告"])


@router.post("/generate/{user_id}")
def generate_report(user_id: int, report_type: str = "weekly", db: Session = Depends(get_db)):
    """生成报告（周报/月报）"""
    days = 7 if report_type == "weekly" else 30
    period_end = date.today()
    period_start = period_end - timedelta(days=days)
    start_dt = datetime.combine(period_start, datetime.min.time())

    # --- 血糖分析 ---
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_dt)
    ).all()

    glucose_analysis = None
    if glucose_records:
        values = [r.value for r in glucose_records]
        high_count = sum(1 for v in values if v > 7.0)
        low_count = sum(1 for v in values if v < 3.9)
        glucose_analysis = {
            "count": len(values),
            "average": round(sum(values) / len(values), 2),
            "max": max(values),
            "min": min(values),
            "high_count": high_count,
            "low_count": low_count,
        }

    # --- 血压分析 ---
    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_dt)
    ).all()

    pressure_analysis = None
    if bp_records:
        sys_vals = [r.systolic for r in bp_records]
        dia_vals = [r.diastolic for r in bp_records]
        high_bp = sum(1 for s, d in zip(sys_vals, dia_vals) if s >= 140 or d >= 90)
        pressure_analysis = {
            "count": len(bp_records),
            "avg_systolic": round(sum(sys_vals) / len(sys_vals), 1),
            "avg_diastolic": round(sum(dia_vals) / len(dia_vals), 1),
            "max_systolic": max(sys_vals),
            "min_systolic": min(sys_vals),
            "high_count": high_bp,
        }

    # --- 体重分析 ---
    weight_records = db.query(Weight).filter(
        and_(Weight.user_id == user_id, Weight.measured_at >= start_dt)
    ).all()

    weight_analysis = None
    if weight_records:
        w_vals = [r.value for r in weight_records]
        weight_analysis = {
            "count": len(w_vals),
            "average": round(sum(w_vals) / len(w_vals), 1),
            "latest": w_vals[-1] if w_vals else None,
            "change": round(w_vals[-1] - w_vals[0], 1) if len(w_vals) >= 2 else 0,
        }

    # --- 用药依从性 ---
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_dt)
    ).all()

    medication_adherence = None
    if med_logs:
        taken = sum(1 for l in med_logs if l.status == "taken")
        medication_adherence = {
            "total": len(med_logs),
            "taken": taken,
            "missed": sum(1 for l in med_logs if l.status == "missed"),
            "adherence_rate": round(taken / len(med_logs) * 100, 1),
        }

    # --- 异常事件 ---
    abnormal = []
    if glucose_analysis and glucose_analysis["high_count"] > 0:
        abnormal.append({"type": "blood_glucose_high", "count": glucose_analysis["high_count"],
                         "description": f"血糖偏高{glucose_analysis['high_count']}次"})
    if glucose_analysis and glucose_analysis["low_count"] > 0:
        abnormal.append({"type": "blood_glucose_low", "count": glucose_analysis["low_count"],
                         "description": f"血糖偏低{glucose_analysis['low_count']}次"})
    if pressure_analysis and pressure_analysis["high_count"] > 0:
        abnormal.append({"type": "blood_pressure_high", "count": pressure_analysis["high_count"],
                         "description": f"血压偏高{pressure_analysis['high_count']}次"})

    # --- 风险等级 ---
    risk_score = 0
    if glucose_analysis:
        if glucose_analysis["average"] > 8.0:
            risk_score += 2
        elif glucose_analysis["average"] > 7.0:
            risk_score += 1
    if pressure_analysis:
        if pressure_analysis["avg_systolic"] > 140:
            risk_score += 2
        elif pressure_analysis["avg_systolic"] > 130:
            risk_score += 1
    if medication_adherence and medication_adherence["adherence_rate"] < 80:
        risk_score += 1

    risk_level = "low" if risk_score <= 1 else ("medium" if risk_score <= 3 else "high")

    # --- 汇总 ---
    summary = {
        "period": f"{period_start} ~ {period_end}",
        "glucose_avg": glucose_analysis["average"] if glucose_analysis else None,
        "pressure_avg": f"{pressure_analysis['avg_systolic']}/{pressure_analysis['avg_diastolic']}" if pressure_analysis else None,
        "weight_latest": weight_analysis["latest"] if weight_analysis else None,
        "medication_adherence": medication_adherence["adherence_rate"] if medication_adherence else None,
        "abnormal_count": len(abnormal),
        "risk_level": risk_level,
    }

    # --- AI 建议（简化生成） ---
    suggestions = []
    if glucose_analysis and glucose_analysis["average"] > 7.0:
        suggestions.append("血糖控制需要加强，建议关注饮食结构，减少高GI食物摄入。")
    if pressure_analysis and pressure_analysis["avg_systolic"] > 130:
        suggestions.append("血压偏高，建议减少钠盐摄入，保持规律运动，按时服药。")
    if medication_adherence and medication_adherence["adherence_rate"] < 90:
        suggestions.append("用药依从性不足，请坚持按时服药，可设置服药提醒。")
    if not suggestions:
        suggestions.append("各项指标控制良好，请继续保持当前的健康管理方案。")

    ai_suggestions = "\n".join(f"{i+1}. {s}" for i, s in enumerate(suggestions))

    # --- 保存报告 ---
    report = HealthReport(
        user_id=user_id,
        report_type=report_type,
        period_start=period_start,
        period_end=period_end,
        summary=summary,
        glucose_analysis=glucose_analysis,
        pressure_analysis=pressure_analysis,
        weight_analysis=weight_analysis,
        medication_adherence=medication_adherence,
        abnormal_events=abnormal,
        ai_suggestions=ai_suggestions,
        risk_level=risk_level,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {"success": True, "data": _report_to_dict(report)}


@router.get("/{user_id}")
def get_reports(user_id: int, limit: int = 10, db: Session = Depends(get_db)):
    """获取报告列表"""
    reports = db.query(HealthReport).filter(
        HealthReport.user_id == user_id
    ).order_by(desc(HealthReport.created_at)).limit(limit).all()
    return {"data": [_report_to_dict(r) for r in reports]}


@router.get("/detail/{report_id}")
def get_report_detail(report_id: int, db: Session = Depends(get_db)):
    """获取报告详情"""
    report = db.query(HealthReport).filter(HealthReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    return {"data": _report_to_dict(report)}


# --- 辅助函数 ---

def _report_to_dict(r: HealthReport) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "report_type": r.report_type,
        "period_start": str(r.period_start),
        "period_end": str(r.period_end),
        "summary": r.summary,
        "glucose_analysis": r.glucose_analysis,
        "pressure_analysis": r.pressure_analysis,
        "weight_analysis": r.weight_analysis,
        "medication_adherence": r.medication_adherence,
        "abnormal_events": r.abnormal_events,
        "ai_suggestions": r.ai_suggestions,
        "risk_level": r.risk_level,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }
