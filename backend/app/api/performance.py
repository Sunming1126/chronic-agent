"""绩效统计 API"""

import logging
import random
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date, timedelta

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.performance import PerformanceMetric
from ..models.followup_task import FollowUpTaskItem
from ..models.call_log import CallLog
from ..models.alert import Alert

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/performance", tags=["绩效统计"])


# ---- Pydantic ----

class CalculateRequest(BaseModel):
    period_type: str = "monthly"            # daily/weekly/monthly/quarterly
    start_date: str                          # YYYY-MM-DD
    end_date: str                            # YYYY-MM-DD
    staff_ids: Optional[list[int]] = None    # 为空则计算全部


# ---- 绩效概览 ----

@router.get("/summary")
def performance_summary(
    period_type: str = Query("monthly", description="周期类型: daily/weekly/monthly/quarterly"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """当前周期绩效概览"""
    now = datetime.now()

    # 确定当前周期范围
    if period_type == "daily":
        period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        period_end = period_start + timedelta(days=1)
    elif period_type == "weekly":
        weekday = now.weekday()
        period_start = (now - timedelta(days=weekday)).replace(hour=0, minute=0, second=0, microsecond=0)
        period_end = period_start + timedelta(days=7)
    elif period_type == "quarterly":
        quarter_month = ((now.month - 1) // 3) * 3 + 1
        period_start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        next_quarter = quarter_month + 3
        if next_quarter > 12:
            period_end = now.replace(year=now.year + 1, month=next_quarter - 12, day=1,
                                     hour=0, minute=0, second=0, microsecond=0)
        else:
            period_end = now.replace(month=next_quarter, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:  # monthly
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            period_end = now.replace(year=now.year + 1, month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            period_end = now.replace(month=now.month + 1, day=1, hour=0, minute=0, second=0, microsecond=0)

    # 查询当前周期的绩效记录
    metrics = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.period_type == period_type,
            PerformanceMetric.period_start >= period_start,
            PerformanceMetric.period_end <= period_end,
        )
        .all()
    )

    total_staff = len(set(m.staff_id for m in metrics)) if metrics else 0
    avg_completion = (
        round(sum(m.followup_completion_rate or 0 for m in metrics) / len(metrics), 1)
        if metrics else 0
    )
    avg_satisfaction = (
        round(sum(m.satisfaction_avg for m in metrics if m.satisfaction_avg) /
              len([m for m in metrics if m.satisfaction_avg]), 2)
        if any(m.satisfaction_avg for m in metrics) else 0
    )
    total_alerts_handled = sum(m.alerts_handled or 0 for m in metrics)
    avg_score = (
        round(sum(m.overall_score for m in metrics if m.overall_score) /
              len([m for m in metrics if m.overall_score]), 1)
        if any(m.overall_score for m in metrics) else 0
    )

    return {
        "data": {
            "periodType": period_type,
            "periodStart": period_start.strftime("%Y-%m-%d"),
            "periodEnd": period_end.strftime("%Y-%m-%d"),
            "totalStaff": total_staff,
            "avgCompletionRate": avg_completion,
            "avgSatisfaction": avg_satisfaction,
            "totalAlertsHandled": total_alerts_handled,
            "avgOverallScore": avg_score,
        }
    }


# ---- 个人绩效 ----

@router.get("/staff/{staff_id}")
def staff_performance(
    staff_id: int,
    period_type: Optional[str] = Query(None, description="周期类型"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYY-MM-DD"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """个人绩效指标"""
    query = db.query(PerformanceMetric).filter(PerformanceMetric.staff_id == staff_id)

    if period_type:
        query = query.filter(PerformanceMetric.period_type == period_type)
    if start_date:
        query = query.filter(PerformanceMetric.period_start >= start_date)
    if end_date:
        query = query.filter(PerformanceMetric.period_end <= end_date)

    metrics = query.order_by(PerformanceMetric.period_start.desc()).all()

    if not metrics:
        return {"data": [], "message": "暂无该员工的绩效数据"}

    # 获取员工信息
    staff = db.query(SysUser).filter(SysUser.id == staff_id).first()
    staff_name = staff.name if staff else f"员工{staff_id}"

    return {
        "data": {
            "staffId": staff_id,
            "staffName": staff_name,
            "records": [
                {
                    "id": m.id,
                    "periodType": m.period_type,
                    "periodStart": m.period_start.strftime("%Y-%m-%d") if m.period_start else None,
                    "periodEnd": m.period_end.strftime("%Y-%m-%d") if m.period_end else None,
                    "followupTotal": m.followup_total,
                    "followupCompleted": m.followup_completed,
                    "followupCompletionRate": m.followup_completion_rate,
                    "callTotal": m.call_total,
                    "callDurationMinutes": m.call_duration_minutes,
                    "patientsManaged": m.patients_managed,
                    "alertsHandled": m.alerts_handled,
                    "satisfactionAvg": m.satisfaction_avg,
                    "overallScore": m.overall_score,
                    "ranking": m.ranking,
                }
                for m in metrics
            ],
        }
    }


# ---- 排名 ----

@router.get("/ranking")
def performance_ranking(
    period_type: str = Query("monthly", description="周期类型"),
    top_n: int = Query(20, ge=1, le=100, description="排名前N"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """员工绩效排名"""
    # 取该周期类型中最新一批数据
    latest = (
        db.query(sa_func.max(PerformanceMetric.period_start))
        .filter(PerformanceMetric.period_type == period_type)
        .scalar()
    )
    if not latest:
        return {"data": []}

    metrics = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.period_type == period_type,
            PerformanceMetric.period_start == latest,
        )
        .order_by(PerformanceMetric.overall_score.desc().nullslast())
        .limit(top_n)
        .all()
    )

    # 批量获取员工名称
    staff_ids = [m.staff_id for m in metrics]
    staff_map = {}
    if staff_ids:
        staffs = db.query(SysUser).filter(SysUser.id.in_(staff_ids)).all()
        staff_map = {s.id: s.name for s in staffs}

    result = []
    for rank, m in enumerate(metrics, 1):
        result.append({
            "rank": rank,
            "staffId": m.staff_id,
            "staffName": staff_map.get(m.staff_id, f"员工{m.staff_id}"),
            "followupCompletionRate": m.followup_completion_rate,
            "callTotal": m.call_total,
            "patientsManaged": m.patients_managed,
            "alertsHandled": m.alerts_handled,
            "satisfactionAvg": m.satisfaction_avg,
            "overallScore": m.overall_score,
        })

    return {"data": result}


# ---- 部门统计 ----

@router.get("/department")
def department_stats(
    period_type: str = Query("monthly", description="周期类型"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """部门聚合统计"""
    # 取最新周期数据
    latest = (
        db.query(sa_func.max(PerformanceMetric.period_start))
        .filter(PerformanceMetric.period_type == period_type)
        .scalar()
    )
    if not latest:
        return {"data": []}

    metrics = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.period_type == period_type,
            PerformanceMetric.period_start == latest,
        )
        .all()
    )

    # 当前模型没有department字段，按全员聚合为一个部门
    staff_count = len(set(m.staff_id for m in metrics))
    avg_completion = (
        round(sum(m.followup_completion_rate or 0 for m in metrics) / len(metrics), 1)
        if metrics else 0
    )
    avg_satisfaction = (
        round(sum(m.satisfaction_avg for m in metrics if m.satisfaction_avg) /
              max(len([m for m in metrics if m.satisfaction_avg]), 1), 2)
    )
    total_followups = sum(m.followup_total or 0 for m in metrics)
    total_calls = sum(m.call_total or 0 for m in metrics)
    total_alerts = sum(m.alerts_handled or 0 for m in metrics)
    avg_score = (
        round(sum(m.overall_score for m in metrics if m.overall_score) /
              max(len([m for m in metrics if m.overall_score]), 1), 1)
    )

    return {
        "data": [
            {
                "department": "慢病管理部",
                "staffCount": staff_count,
                "avgCompletionRate": avg_completion,
                "avgSatisfaction": avg_satisfaction,
                "totalFollowups": total_followups,
                "totalCalls": total_calls,
                "totalAlertsHandled": total_alerts,
                "avgOverallScore": avg_score,
            }
        ]
    }


# ---- 趋势 ----

@router.get("/trend")
def performance_trend(
    staff_id: Optional[int] = Query(None, description="员工ID，为空则全员"),
    period_type: str = Query("monthly", description="周期类型"),
    limit: int = Query(12, ge=1, le=36, description="返回最近N个周期"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """绩效趋势"""
    query = db.query(PerformanceMetric).filter(PerformanceMetric.period_type == period_type)
    if staff_id:
        query = query.filter(PerformanceMetric.staff_id == staff_id)

    # 按周期分组聚合
    periods = (
        query.with_entities(
            PerformanceMetric.period_start,
            sa_func.avg(PerformanceMetric.followup_completion_rate).label("avg_completion"),
            sa_func.avg(PerformanceMetric.satisfaction_avg).label("avg_satisfaction"),
            sa_func.avg(PerformanceMetric.overall_score).label("avg_score"),
            sa_func.sum(PerformanceMetric.alerts_handled).label("total_alerts"),
        )
        .group_by(PerformanceMetric.period_start)
        .order_by(PerformanceMetric.period_start.desc())
        .limit(limit)
        .all()
    )

    # 倒序排列为时间正序
    periods = list(reversed(periods))

    return {
        "data": {
            "labels": [p.period_start.strftime("%Y-%m-%d") if p.period_start else "" for p in periods],
            "completionRate": [round(p.avg_completion, 1) if p.avg_completion else 0 for p in periods],
            "satisfaction": [round(p.avg_satisfaction, 2) if p.avg_satisfaction else 0 for p in periods],
            "overallScore": [round(p.avg_score, 1) if p.avg_score else 0 for p in periods],
            "alertsHandled": [int(p.total_alerts or 0) for p in periods],
        }
    }


# ---- 触发绩效计算 ----

@router.post("/calculate")
def calculate_performance(
    data: CalculateRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """触发绩效计算（创建/更新 PerformanceMetric 记录）"""
    try:
        start_dt = datetime.strptime(data.start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(data.end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，需 YYYY-MM-DD")

    if start_dt > end_dt:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")

    # 确定要计算的员工列表
    if data.staff_ids:
        staff_ids = data.staff_ids
    else:
        # 获取所有启用的系统用户
        staffs = db.query(SysUser).filter(SysUser.status == 1).all()
        staff_ids = [s.id for s in staffs]

    if not staff_ids:
        return {"success": True, "message": "无可计算的员工", "calculated": 0}

    calculated_count = 0

    for sid in staff_ids:
        # 随访统计
        followup_total = (
            db.query(sa_func.count(FollowUpTaskItem.id))
            .filter(
                FollowUpTaskItem.assignee_id == sid,
                FollowUpTaskItem.scheduled_date >= start_dt.date(),
                FollowUpTaskItem.scheduled_date <= end_dt.date(),
            )
            .scalar() or 0
        )
        followup_completed = (
            db.query(sa_func.count(FollowUpTaskItem.id))
            .filter(
                FollowUpTaskItem.assignee_id == sid,
                FollowUpTaskItem.scheduled_date >= start_dt.date(),
                FollowUpTaskItem.scheduled_date <= end_dt.date(),
                FollowUpTaskItem.status == "已完成",
            )
            .scalar() or 0
        )
        completion_rate = round(followup_completed / followup_total * 100, 1) if followup_total > 0 else 0

        # 通话统计
        call_total = (
            db.query(sa_func.count(CallLog.id))
            .filter(
                CallLog.operator_id == sid,
                CallLog.call_time >= start_dt,
                CallLog.call_time <= end_dt,
            )
            .scalar() or 0
        )
        call_duration = (
            db.query(sa_func.sum(CallLog.duration))
            .filter(
                CallLog.operator_id == sid,
                CallLog.call_time >= start_dt,
                CallLog.call_time <= end_dt,
            )
            .scalar() or 0
        )
        call_duration_minutes = round(call_duration / 60.0, 1)

        # 预警处理
        alerts_handled = (
            db.query(sa_func.count(Alert.id))
            .filter(
                Alert.assigned_to == sid,
                Alert.is_handled == True,
                Alert.updated_at >= start_dt,
                Alert.updated_at <= end_dt,
            )
            .scalar() or 0
        )

        # 管理患者数（分配给该员工的随访任务涉及的不同患者数）
        patients_managed = (
            db.query(sa_func.count(sa_func.distinct(FollowUpTaskItem.patient_id)))
            .filter(
                FollowUpTaskItem.assignee_id == sid,
                FollowUpTaskItem.scheduled_date >= start_dt.date(),
                FollowUpTaskItem.scheduled_date <= end_dt.date(),
            )
            .scalar() or 0
        )

        # 满意度（mock: 基于完成率生成合理的满意度评分）
        satisfaction_avg = round(3.0 + completion_rate / 100 * 2.0 + random.uniform(-0.3, 0.3), 2)
        satisfaction_avg = max(1.0, min(5.0, satisfaction_avg))

        # 综合评分计算（加权）
        # 完成率40% + 通话量15% + 管理患者数15% + 预警处理15% + 满意度15%
        call_score = min(call_total / max(followup_total, 1) * 100, 100) if followup_total else 50
        patient_score = min(patients_managed * 5, 100)
        alert_score = min(alerts_handled * 10, 100)
        satisfaction_score = (satisfaction_avg / 5.0) * 100

        overall_score = round(
            completion_rate * 0.4 +
            call_score * 0.15 +
            patient_score * 0.15 +
            alert_score * 0.15 +
            satisfaction_score * 0.15,
            1,
        )

        # 查找已有记录或创建新记录
        existing = (
            db.query(PerformanceMetric)
            .filter(
                PerformanceMetric.staff_id == sid,
                PerformanceMetric.period_type == data.period_type,
                PerformanceMetric.period_start == start_dt,
                PerformanceMetric.period_end == end_dt,
            )
            .first()
        )

        if existing:
            existing.followup_total = followup_total
            existing.followup_completed = followup_completed
            existing.followup_completion_rate = completion_rate
            existing.call_total = call_total
            existing.call_duration_minutes = call_duration_minutes
            existing.patients_managed = patients_managed
            existing.alerts_handled = alerts_handled
            existing.satisfaction_avg = satisfaction_avg
            existing.overall_score = overall_score
        else:
            metric = PerformanceMetric(
                staff_id=sid,
                period_type=data.period_type,
                period_start=start_dt,
                period_end=end_dt,
                followup_total=followup_total,
                followup_completed=followup_completed,
                followup_completion_rate=completion_rate,
                call_total=call_total,
                call_duration_minutes=call_duration_minutes,
                patients_managed=patients_managed,
                alerts_handled=alerts_handled,
                satisfaction_avg=satisfaction_avg,
                overall_score=overall_score,
            )
            db.add(metric)

        calculated_count += 1

    # 计算排名
    db.flush()
    period_metrics = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.period_type == data.period_type,
            PerformanceMetric.period_start == start_dt,
            PerformanceMetric.period_end == end_dt,
        )
        .order_by(PerformanceMetric.overall_score.desc().nullslast())
        .all()
    )
    for rank, m in enumerate(period_metrics, 1):
        m.ranking = rank

    db.commit()
    logger.info(
        "绩效计算完成: period=%s, range=%s~%s, staff=%d, by=%s",
        data.period_type, data.start_date, data.end_date, calculated_count, current_user.username,
    )
    return {
        "success": True,
        "data": {
            "calculated": calculated_count,
            "periodType": data.period_type,
            "startDate": data.start_date,
            "endDate": data.end_date,
        },
    }
