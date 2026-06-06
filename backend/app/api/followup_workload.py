"""工作量看板 API — WorkloadBoard.vue"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc, case
from typing import Optional
from datetime import date

from ..database.base import get_db
from ..models.followup_task import FollowUpTaskItem
from ..models.medical_employee import MedicalEmployee

router = APIRouter(prefix="/api/followup-workload", tags=["工作量看板"])


@router.get("/stats")
def workload_stats(db: Session = Depends(get_db)):
    """今日工作量统计"""
    today = date.today()
    today_total = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.scheduled_date == today).count()
    completed = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date == today,
        FollowUpTaskItem.status == "已完成",
    ).count()
    in_progress = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date == today,
        FollowUpTaskItem.status == "待处理",
    ).count()
    overdue = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date < today,
        FollowUpTaskItem.status == "待处理",
    ).count()

    return {
        "todayTasks": today_total,
        "completed": completed,
        "inProgress": in_progress,
        "overdue": overdue,
    }


@router.get("/staff")
def staff_workload(db: Session = Depends(get_db)):
    """员工工作量列表"""
    # 聚合 task_items 按 assignee_name
    rows = (
        db.query(
            FollowUpTaskItem.assignee_name,
            sqlfunc.count(FollowUpTaskItem.id).label("assigned"),
            sqlfunc.sum(case((FollowUpTaskItem.status == "已完成", 1), else_=0)).label("completed"),
            sqlfunc.sum(case((FollowUpTaskItem.status == "待处理", 1), else_=0)).label("in_progress"),
        )
        .filter(FollowUpTaskItem.assignee_name.isnot(None))
        .group_by(FollowUpTaskItem.assignee_name)
        .all()
    )

    # 获取员工的职称信息
    emp_map = {}
    employees = db.query(MedicalEmployee).filter(MedicalEmployee.status == 1).all()
    for e in employees:
        emp_map[e.name] = e.job_title or ""

    result = []
    for r in rows:
        assigned = r.assigned or 0
        completed = int(r.completed or 0)
        in_progress = int(r.in_progress or 0)
        rate = round(completed / assigned * 100, 1) if assigned > 0 else 0
        result.append({
            "name": r.assignee_name,
            "role": emp_map.get(r.assignee_name, ""),
            "assigned": assigned,
            "completed": completed,
            "inProgress": in_progress,
            "completionRate": rate,
            "avgDuration": 15,  # 默认值，后续可扩展
        })
    # 按完成率降序
    result.sort(key=lambda x: x["completionRate"], reverse=True)
    return result


@router.get("/chart")
def workload_chart(days: int = Query(7, ge=1, le=30), db: Session = Depends(get_db)):
    """柱状图数据 — 最近N天每日任务完成情况"""
    from datetime import timedelta
    today = date.today()
    start = today - timedelta(days=days - 1)

    rows = (
        db.query(
            FollowUpTaskItem.scheduled_date,
            sqlfunc.count(FollowUpTaskItem.id).label("total"),
            sqlfunc.sum(case((FollowUpTaskItem.status == "已完成", 1), else_=0)).label("completed"),
        )
        .filter(FollowUpTaskItem.scheduled_date >= start, FollowUpTaskItem.scheduled_date <= today)
        .group_by(FollowUpTaskItem.scheduled_date)
        .order_by(FollowUpTaskItem.scheduled_date)
        .all()
    )

    data_map = {}
    for r in rows:
        d = r.scheduled_date.strftime("%m-%d") if r.scheduled_date else ""
        data_map[d] = {"total": r.total or 0, "completed": int(r.completed or 0)}

    dates = []
    totals = []
    completions = []
    for i in range(days):
        d = (start + timedelta(days=i)).strftime("%m-%d")
        dates.append(d)
        info = data_map.get(d, {"total": 0, "completed": 0})
        totals.append(info["total"])
        completions.append(info["completed"])

    return {"dates": dates, "totals": totals, "completions": completions}
