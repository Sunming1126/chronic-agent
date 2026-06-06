"""Dashboard 聚合数据 + 风险评估 API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from datetime import datetime, timedelta

from ..database.base import get_db
from ..models.health_data import BloodGlucose, BloodPressure, Weight
from ..models.medication import Medication, MedicationLog
from ..models.exercise import ExerciseRecord
from ..models.diet import DietRecord
from ..models.health_goal import HealthGoal

router = APIRouter(prefix="/api", tags=["Dashboard"])


@router.get("/dashboard/{user_id}")
def get_dashboard(user_id: int, db: Session = Depends(get_db)):
    """聚合Dashboard所有数据"""
    now = datetime.now()
    seven_days_ago = now - timedelta(days=7)

    # --- 血糖统计 ---
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= seven_days_ago)
    ).order_by(BloodGlucose.measured_at).all()

    glucose_values = [r.value for r in glucose_records]
    glucose_avg = round(sum(glucose_values) / len(glucose_values), 1) if glucose_values else 0

    # 按天和类型归类用于图表
    glucose_chart = []
    for r in glucose_records:
        glucose_chart.append({
            "date": r.measured_at.strftime("%m-%d"),
            "time": r.measured_at.strftime("%H:%M"),
            "value": r.value,
            "type": r.measurement_type.value if r.measurement_type else "random",
        })

    # --- 血压统计 ---
    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= seven_days_ago)
    ).order_by(BloodPressure.measured_at).all()

    systolic_avg = round(sum(r.systolic for r in bp_records) / len(bp_records)) if bp_records else 0
    diastolic_avg = round(sum(r.diastolic for r in bp_records) / len(bp_records)) if bp_records else 0

    bp_chart = []
    for r in bp_records:
        bp_chart.append({
            "date": r.measured_at.strftime("%m-%d"),
            "systolic": r.systolic,
            "diastolic": r.diastolic,
            "heart_rate": r.heart_rate,
        })

    # --- 体重统计 ---
    weight_records = db.query(Weight).filter(
        and_(Weight.user_id == user_id, Weight.measured_at >= seven_days_ago)
    ).order_by(Weight.measured_at).all()

    latest_weight = weight_records[-1].value if weight_records else 0
    latest_bmi = weight_records[-1].bmi if weight_records else 0

    # --- 连续监测天数 ---
    all_dates = set()
    for r in glucose_records:
        all_dates.add(r.measured_at.date())
    for r in bp_records:
        all_dates.add(r.measured_at.date())
    monitoring_days = len(all_dates)

    # --- 异常次数 ---
    abnormal_count = 0
    abnormal_count += sum(1 for v in glucose_values if v > 7.0 or v < 3.9)
    abnormal_count += sum(1 for r in bp_records if r.systolic >= 140 or r.diastolic >= 90)

    # --- 用药依从性 ---
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= seven_days_ago)
    ).all()
    med_total = len(med_logs)
    med_taken = sum(1 for l in med_logs if l.status == "taken")
    med_adherence = round(med_taken / med_total * 100, 1) if med_total > 0 else 100

    # --- 运动统计 ---
    exercises = db.query(ExerciseRecord).filter(
        and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= seven_days_ago)
    ).all()
    exercise_minutes = sum(r.duration for r in exercises)
    exercise_target = 150  # 每周目标分钟
    exercise_progress = round(exercise_minutes / exercise_target * 100, 1)

    return {
        "data": {
            "stats": {
                "glucose_avg": glucose_avg,
                "blood_pressure": f"{systolic_avg}/{diastolic_avg}" if systolic_avg else "暂无",
                "monitoring_days": monitoring_days,
                "abnormal_count": abnormal_count,
                "weight": latest_weight,
                "bmi": latest_bmi,
                "medication_adherence": med_adherence,
                "exercise_minutes": exercise_minutes,
                "exercise_progress": exercise_progress,
            },
            "glucose_chart": glucose_chart,
            "bp_chart": bp_chart,
        }
    }


@router.get("/risk-assessment/{user_id}")
def get_risk_assessment(user_id: int, db: Session = Depends(get_db)):
    """综合风险评估"""
    now = datetime.now()
    thirty_days = now - timedelta(days=30)

    # --- 血糖评分 ---
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= thirty_days)
    ).all()

    glucose_score = 100
    glucose_detail = "暂无数据"
    if glucose_records:
        values = [r.value for r in glucose_records]
        avg = sum(values) / len(values)
        if avg <= 7.0:
            glucose_score = 90
            glucose_detail = f"血糖控制良好，平均{round(avg,1)} mmol/L"
        elif avg <= 8.5:
            glucose_score = 70
            glucose_detail = f"血糖控制一般，平均{round(avg,1)} mmol/L，建议加强管理"
        elif avg <= 10.0:
            glucose_score = 50
            glucose_detail = f"血糖控制较差，平均{round(avg,1)} mmol/L，需要关注"
        else:
            glucose_score = 30
            glucose_detail = f"血糖控制不佳，平均{round(avg,1)} mmol/L，建议尽快就医"

    # --- 血压评分 ---
    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= thirty_days)
    ).all()

    bp_score = 100
    bp_detail = "暂无数据"
    if bp_records:
        avg_sys = sum(r.systolic for r in bp_records) / len(bp_records)
        avg_dia = sum(r.diastolic for r in bp_records) / len(bp_records)
        if avg_sys < 130 and avg_dia < 85:
            bp_score = 90
            bp_detail = f"血压控制良好，平均{round(avg_sys)}/{round(avg_dia)} mmHg"
        elif avg_sys < 140 and avg_dia < 90:
            bp_score = 70
            bp_detail = f"血压控制一般，平均{round(avg_sys)}/{round(avg_dia)} mmHg"
        else:
            bp_score = 40
            bp_detail = f"血压偏高，平均{round(avg_sys)}/{round(avg_dia)} mmHg，需要关注"

    # --- BMI 评分 ---
    weight_record = db.query(Weight).filter(
        Weight.user_id == user_id
    ).order_by(desc(Weight.measured_at)).first()

    bmi_score = 100
    bmi_detail = "暂无数据"
    if weight_record and weight_record.bmi:
        bmi = weight_record.bmi
        if 18.5 <= bmi < 24:
            bmi_score = 90
            bmi_detail = f"体重正常，BMI {bmi}"
        elif 24 <= bmi < 28:
            bmi_score = 65
            bmi_detail = f"超重，BMI {bmi}，建议控制体重"
        elif bmi >= 28:
            bmi_score = 40
            bmi_detail = f"肥胖，BMI {bmi}，建议减重"
        else:
            bmi_score = 60
            bmi_detail = f"偏瘦，BMI {bmi}"

    # --- 运动评分 ---
    exercises = db.query(ExerciseRecord).filter(
        and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= now - timedelta(days=7))
    ).all()
    total_min = sum(r.duration for r in exercises)

    exercise_score = 100
    if total_min >= 150:
        exercise_score = 90
        exercise_detail = f"运动达标，本周{total_min}分钟"
    elif total_min >= 90:
        exercise_score = 65
        exercise_detail = f"运动不足，本周{total_min}分钟，目标150分钟"
    else:
        exercise_score = 40
        exercise_detail = f"运动严重不足，本周仅{total_min}分钟"

    # --- 用药依从性评分 ---
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= now - timedelta(days=7))
    ).all()

    med_score = 100
    med_detail = "暂无用药记录"
    if med_logs:
        taken = sum(1 for l in med_logs if l.status == "taken")
        rate = taken / len(med_logs) * 100
        if rate >= 90:
            med_score = 90
            med_detail = f"用药依从性良好，{round(rate, 1)}%"
        elif rate >= 70:
            med_score = 60
            med_detail = f"用药依从性一般，{round(rate, 1)}%，请坚持服药"
        else:
            med_score = 30
            med_detail = f"用药依从性差，{round(rate, 1)}%，请务必按时服药"

    # --- 综合评分 ---
    weights = {"glucose": 0.3, "bp": 0.25, "bmi": 0.15, "exercise": 0.15, "medication": 0.15}
    overall = round(
        glucose_score * weights["glucose"]
        + bp_score * weights["bp"]
        + bmi_score * weights["bmi"]
        + exercise_score * weights["exercise"]
        + med_score * weights["medication"],
        1
    )

    if overall >= 80:
        risk_level = "low"
        overall_detail = "整体健康状况良好，请继续保持"
    elif overall >= 60:
        risk_level = "medium"
        overall_detail = "存在一定健康风险，建议加强管理"
    else:
        risk_level = "high"
        overall_detail = "健康风险较高，建议尽快咨询医生"

    return {
        "data": {
            "overall_score": overall,
            "risk_level": risk_level,
            "overall_detail": overall_detail,
            "details": {
                "glucose": {"score": glucose_score, "detail": glucose_detail},
                "blood_pressure": {"score": bp_score, "detail": bp_detail},
                "bmi": {"score": bmi_score, "detail": bmi_detail},
                "exercise": {"score": exercise_score, "detail": exercise_detail},
                "medication": {"score": med_score, "detail": med_detail},
            }
        }
    }
