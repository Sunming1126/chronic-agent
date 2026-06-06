"""数据监控大屏 API"""

import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func, cast, Date
from typing import Optional
from datetime import datetime, date, timedelta

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.user import User
from ..models.alert import Alert
from ..models.health_data import HealthData
from ..models.follow_up import FollowUpRecord, FollowUpPlan
from ..models.patient_profile import PatientProfile

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/monitor", tags=["数据监控大屏"])


@router.get("/overview")
def city_overview(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """全市概览"""
    total_patients = db.query(sa_func.count(User.id)).scalar() or 0
    total_staff = db.query(sa_func.count(SysUser.id)).filter(SysUser.status == 1).scalar() or 0

    # 活跃预警（未处理）
    active_alerts = (
        db.query(sa_func.count(Alert.id))
        .filter(Alert.is_handled == False)
        .scalar() or 0
    )

    # 今日随访
    today = date.today()
    today_followups = (
        db.query(sa_func.count(FollowUpRecord.id))
        .filter(cast(FollowUpRecord.visit_date, Date) == today)
        .scalar() or 0
    )

    # 管理覆盖率（有建档的患者 / 总患者数）
    profiled_patients = db.query(sa_func.count(PatientProfile.id)).scalar() or 0
    coverage_rate = round(profiled_patients / total_patients * 100, 1) if total_patients > 0 else 0

    return {
        "data": {
            "totalPatients": total_patients,
            "totalStaff": total_staff,
            "activeAlerts": active_alerts,
            "todayFollowups": today_followups,
            "managementCoverageRate": coverage_rate,
            "profiledPatients": profiled_patients,
        }
    }


@router.get("/realtime")
def realtime_data(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """实时数据"""
    # 最新10条健康数据
    latest_health = (
        db.query(HealthData)
        .order_by(HealthData.created_at.desc())
        .limit(10)
        .all()
    )
    health_list = [
        {
            "id": h.id,
            "userId": h.user_id,
            "dataType": h.data_type,
            "measuredAt": h.measured_at.strftime("%Y-%m-%d %H:%M") if h.measured_at else None,
            "createdAt": h.created_at.strftime("%Y-%m-%d %H:%M") if h.created_at else None,
            "notes": h.notes,
        }
        for h in latest_health
    ]

    # 最新5条预警
    latest_alerts = (
        db.query(Alert)
        .order_by(Alert.created_at.desc())
        .limit(5)
        .all()
    )
    alert_list = [
        {
            "id": a.id,
            "userId": a.user_id,
            "alertType": a.alert_type,
            "severity": a.severity,
            "title": a.title,
            "message": a.message,
            "isHandled": a.is_handled,
            "createdAt": a.created_at.strftime("%Y-%m-%d %H:%M") if a.created_at else None,
        }
        for a in latest_alerts
    ]

    # WebSocket 活跃连接数（无法直接从数据库获取，返回估算值）
    active_ws = 0
    try:
        from ..services.event_bus import event_bus
        active_ws = getattr(event_bus, "connection_count", 0)
    except Exception:
        pass

    return {
        "data": {
            "latestHealth": health_list,
            "latestAlerts": alert_list,
            "activeWsConnections": active_ws,
        }
    }


@router.get("/disease-distribution")
def disease_distribution(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """疾病分布饼图数据"""
    diabetes_count = (
        db.query(sa_func.count(User.id))
        .filter(User.disease_type == "diabetes")
        .scalar() or 0
    )
    hypertension_count = (
        db.query(sa_func.count(User.id))
        .filter(User.disease_type == "hypertension")
        .scalar() or 0
    )
    both_count = (
        db.query(sa_func.count(User.id))
        .filter(User.disease_type == "both")
        .scalar() or 0
    )
    total = diabetes_count + hypertension_count + both_count

    return {
        "data": [
            {
                "name": "糖尿病",
                "value": diabetes_count,
                "percentage": round(diabetes_count / total * 100, 1) if total else 0,
            },
            {
                "name": "高血压",
                "value": hypertension_count,
                "percentage": round(hypertension_count / total * 100, 1) if total else 0,
            },
            {
                "name": "糖尿病+高血压",
                "value": both_count,
                "percentage": round(both_count / total * 100, 1) if total else 0,
            },
        ]
    }


@router.get("/management-status")
def management_status(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """管理状态"""
    total_patients = db.query(sa_func.count(User.id)).scalar() or 0
    managed = db.query(sa_func.count(PatientProfile.id)).scalar() or 0
    unmanaged = max(total_patients - managed, 0)

    # 按疾病类型的控制率（有控制目标且近期有随访的占比）
    # 糖尿病患者控制率
    diabetes_users = db.query(User.id).filter(User.disease_type.in_(["diabetes", "both"])).subquery()
    diabetes_total = (
        db.query(sa_func.count(PatientProfile.id))
        .filter(PatientProfile.user_id.in_(db.query(diabetes_users.c.id)))
        .scalar() or 0
    )
    diabetes_controlled = (
        db.query(sa_func.count(PatientProfile.id))
        .filter(
            PatientProfile.user_id.in_(db.query(diabetes_users.c.id)),
            PatientProfile.control_targets.isnot(None),
        )
        .scalar() or 0
    )
    diabetes_control_rate = round(diabetes_controlled / diabetes_total * 100, 1) if diabetes_total else 0

    # 高血压患者控制率
    hypertension_users = db.query(User.id).filter(User.disease_type.in_(["hypertension", "both"])).subquery()
    hypertension_total = (
        db.query(sa_func.count(PatientProfile.id))
        .filter(PatientProfile.user_id.in_(db.query(hypertension_users.c.id)))
        .scalar() or 0
    )
    hypertension_controlled = (
        db.query(sa_func.count(PatientProfile.id))
        .filter(
            PatientProfile.user_id.in_(db.query(hypertension_users.c.id)),
            PatientProfile.control_targets.isnot(None),
        )
        .scalar() or 0
    )
    hypertension_control_rate = round(hypertension_controlled / hypertension_total * 100, 1) if hypertension_total else 0

    # 随访依从率（有活跃随访计划的患者比例）
    active_plans = (
        db.query(sa_func.count(sa_func.distinct(FollowUpPlan.user_id)))
        .filter(FollowUpPlan.status == "active")
        .scalar() or 0
    )
    compliance_rate = round(active_plans / managed * 100, 1) if managed else 0

    return {
        "data": {
            "managed": managed,
            "unmanaged": unmanaged,
            "managedRate": round(managed / total_patients * 100, 1) if total_patients else 0,
            "diabetesControlRate": diabetes_control_rate,
            "hypertensionControlRate": hypertension_control_rate,
            "complianceRate": compliance_rate,
        }
    }


@router.get("/trend")
def thirty_day_trend(
    days: int = Query(30, ge=7, le=90, description="天数范围"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """每日趋势数据"""
    today = date.today()
    start_date = today - timedelta(days=days - 1)

    labels = []
    new_patients = []
    health_records = []
    daily_alerts = []
    daily_followups = []

    for i in range(days):
        d = start_date + timedelta(days=i)
        d_str = d.strftime("%m-%d")
        labels.append(d_str)

        d_start = datetime.combine(d, datetime.min.time())
        d_end = datetime.combine(d, datetime.max.time())

        # 新增患者
        np_count = (
            db.query(sa_func.count(User.id))
            .filter(
                cast(User.created_at, Date) == d,
            )
            .scalar() or 0
        )
        new_patients.append(np_count)

        # 健康数据记录
        hr_count = (
            db.query(sa_func.count(HealthData.id))
            .filter(
                cast(HealthData.created_at, Date) == d,
            )
            .scalar() or 0
        )
        health_records.append(hr_count)

        # 预警
        alert_count = (
            db.query(sa_func.count(Alert.id))
            .filter(
                cast(Alert.created_at, Date) == d,
            )
            .scalar() or 0
        )
        daily_alerts.append(alert_count)

        # 随访
        fu_count = (
            db.query(sa_func.count(FollowUpRecord.id))
            .filter(
                cast(FollowUpRecord.visit_date, Date) == d,
            )
            .scalar() or 0
        )
        daily_followups.append(fu_count)

    return {
        "data": {
            "labels": labels,
            "newPatients": new_patients,
            "healthRecords": health_records,
            "alerts": daily_alerts,
            "followups": daily_followups,
        }
    }
