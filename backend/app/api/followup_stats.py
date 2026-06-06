"""随访统计 API — FollowUpStats.vue"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc, case, extract
from typing import Optional
from datetime import date, datetime, timedelta

from ..database.base import get_db
from ..models.follow_up import FollowUpPlan, FollowUpRecord
from ..models.followup_task import FollowUpTaskItem
from ..models.call_log import CallLog

router = APIRouter(prefix="/api/followup-stats", tags=["随访统计"])


@router.get("/summary")
def stats_summary(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """总体统计概要"""
    q = db.query(FollowUpTaskItem)
    if start_date:
        q = q.filter(FollowUpTaskItem.scheduled_date >= start_date)
    if end_date:
        q = q.filter(FollowUpTaskItem.scheduled_date <= end_date)

    total = q.count()
    completed = q.filter(FollowUpTaskItem.status == "已完成").count()
    rate = round(completed / total * 100, 1) if total > 0 else 0

    # 平均随访间隔（天）— 从随访记录统计
    records = (
        db.query(FollowUpRecord.user_id, FollowUpRecord.visit_date)
        .order_by(FollowUpRecord.user_id, FollowUpRecord.visit_date)
        .all()
    )
    intervals = []
    prev = {}
    for r in records:
        if r.user_id in prev and r.visit_date:
            diff = (r.visit_date - prev[r.user_id]).days
            if 0 < diff < 365:
                intervals.append(diff)
        if r.visit_date:
            prev[r.user_id] = r.visit_date
    avg_interval = round(sum(intervals) / len(intervals)) if intervals else 14

    # 异常率 — 评估为"异常"的随访占比
    abnormal_count = (
        db.query(FollowUpRecord)
        .filter(FollowUpRecord.assessment.in_(["异常", "abnormal", "warning"]))
        .count()
    )
    total_records = db.query(FollowUpRecord).count()
    abnormal_rate = round(abnormal_count / total_records * 100, 1) if total_records > 0 else 0

    return {
        "totalFollowUps": total,
        "completionRate": rate,
        "avgInterval": avg_interval,
        "abnormalRate": abnormal_rate,
    }


@router.get("/trend")
def stats_trend(months: int = Query(12, ge=1, le=24), db: Session = Depends(get_db)):
    """月度趋势数据 (plan vs complete)"""
    today = date.today()

    labels = []
    plan_data = []
    complete_data = []

    for i in range(months - 1, -1, -1):
        # 计算月份
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        label = f"{y}-{m:02d}"
        labels.append(label)

        # 该月任务总量
        plan_count = (
            db.query(FollowUpTaskItem)
            .filter(
                extract("year", FollowUpTaskItem.scheduled_date) == y,
                extract("month", FollowUpTaskItem.scheduled_date) == m,
            )
            .count()
        )
        # 该月已完成
        done_count = (
            db.query(FollowUpTaskItem)
            .filter(
                extract("year", FollowUpTaskItem.scheduled_date) == y,
                extract("month", FollowUpTaskItem.scheduled_date) == m,
                FollowUpTaskItem.status == "已完成",
            )
            .count()
        )

        plan_data.append(plan_count)
        complete_data.append(done_count)

    return {"labels": labels, "plan": plan_data, "complete": complete_data}


@router.get("/distribution")
def stats_distribution(db: Session = Depends(get_db)):
    """随访类型分布饼图"""
    rows = (
        db.query(
            FollowUpTaskItem.follow_type,
            sqlfunc.count(FollowUpTaskItem.id).label("cnt"),
        )
        .filter(FollowUpTaskItem.follow_type.isnot(None))
        .group_by(FollowUpTaskItem.follow_type)
        .all()
    )
    return [{"name": r.follow_type, "value": r.cnt} for r in rows]


@router.get("/ranking")
def stats_ranking(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    """员工绩效排名"""
    rows = (
        db.query(
            FollowUpTaskItem.assignee_name,
            sqlfunc.count(FollowUpTaskItem.id).label("total"),
            sqlfunc.sum(case((FollowUpTaskItem.status == "已完成", 1), else_=0)).label("completed"),
        )
        .filter(FollowUpTaskItem.assignee_name.isnot(None))
        .group_by(FollowUpTaskItem.assignee_name)
        .all()
    )

    result = []
    for r in rows:
        total = r.total or 0
        completed = int(r.completed or 0)
        rate = round(completed / total * 100, 1) if total > 0 else 0
        result.append({
            "name": r.assignee_name,
            "totalTasks": total,
            "completedTasks": completed,
            "completionRate": rate,
            "avgScore": round(3.5 + rate / 100 * 1.5, 1),  # 基于完成率估算评分
        })

    result.sort(key=lambda x: x["completionRate"], reverse=True)
    return result[:limit]
