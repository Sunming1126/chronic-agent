"""Agent 工具调用统计 & 审计日志查询 API"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import Optional
from datetime import datetime, timedelta

from ..database import get_db
from ..models.agent_audit import AgentToolCall, AgentAuditLog

router = APIRouter(prefix="/api/agent-stats", tags=["agent-stats"])


@router.get("/overview")
def get_stats_overview(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """工具调用统计概览"""
    since = datetime.now() - timedelta(days=days)

    # 总调用量
    total_calls = db.query(func.count(AgentToolCall.id)).filter(
        AgentToolCall.created_at >= since
    ).scalar() or 0

    # 成功率
    success_count = db.query(func.count(AgentToolCall.id)).filter(
        AgentToolCall.created_at >= since, AgentToolCall.success == True
    ).scalar() or 0
    success_rate = round(success_count / total_calls * 100, 1) if total_calls > 0 else 0

    # 工具调用排行 Top 10
    top_tools = db.query(
        AgentToolCall.tool_name,
        func.count(AgentToolCall.id).label("call_count"),
        func.avg(AgentToolCall.duration_ms).label("avg_duration"),
    ).filter(
        AgentToolCall.created_at >= since
    ).group_by(AgentToolCall.tool_name).order_by(
        desc("call_count")
    ).limit(10).all()

    # 日均调用量（最近 7 天趋势）
    daily_trend = []
    for i in range(min(days, 7)):
        day_start = datetime.now().replace(hour=0, minute=0, second=0) - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        day_count = db.query(func.count(AgentToolCall.id)).filter(
            AgentToolCall.created_at >= day_start,
            AgentToolCall.created_at < day_end,
        ).scalar() or 0
        daily_trend.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "count": day_count,
        })
    daily_trend.reverse()

    # 平均耗时排行
    slow_tools = db.query(
        AgentToolCall.tool_name,
        func.avg(AgentToolCall.duration_ms).label("avg_duration"),
        func.count(AgentToolCall.id).label("call_count"),
    ).filter(
        AgentToolCall.created_at >= since
    ).group_by(AgentToolCall.tool_name).order_by(
        desc("avg_duration")
    ).limit(10).all()

    return {
        "total_calls": total_calls,
        "success_rate": success_rate,
        "top_tools": [
            {"name": t.tool_name, "count": t.call_count, "avg_duration_ms": round(t.avg_duration or 0)}
            for t in top_tools
        ],
        "daily_trend": daily_trend,
        "slow_tools": [
            {"name": t.tool_name, "avg_duration_ms": round(t.avg_duration or 0), "count": t.call_count}
            for t in slow_tools
        ],
    }


@router.get("/audit-logs")
def get_audit_logs(
    session_id: Optional[str] = None,
    user_id: Optional[int] = None,
    stage: Optional[str] = None,
    days: int = Query(default=7, ge=1, le=90),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """查询审计日志"""
    since = datetime.now() - timedelta(days=days)
    query = db.query(AgentAuditLog).filter(AgentAuditLog.created_at >= since)

    if session_id:
        query = query.filter(AgentAuditLog.session_id == session_id)
    if user_id:
        query = query.filter(AgentAuditLog.user_id == user_id)
    if stage:
        query = query.filter(AgentAuditLog.stage == stage)

    total = query.count()
    logs = query.order_by(desc(AgentAuditLog.created_at)).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": log.id,
                "session_id": log.session_id,
                "user_id": log.user_id,
                "stage": log.stage,
                "detail": log.detail,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ],
    }


@router.get("/tool-calls")
def get_tool_calls(
    tool_name: Optional[str] = None,
    user_id: Optional[int] = None,
    success: Optional[bool] = None,
    days: int = Query(default=7, ge=1, le=90),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """查询工具调用记录"""
    since = datetime.now() - timedelta(days=days)
    query = db.query(AgentToolCall).filter(AgentToolCall.created_at >= since)

    if tool_name:
        query = query.filter(AgentToolCall.tool_name == tool_name)
    if user_id:
        query = query.filter(AgentToolCall.user_id == user_id)
    if success is not None:
        query = query.filter(AgentToolCall.success == success)

    total = query.count()
    calls = query.order_by(desc(AgentToolCall.created_at)).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": c.id,
                "tool_name": c.tool_name,
                "tool_group": c.tool_group,
                "user_id": c.user_id,
                "session_id": c.session_id,
                "success": c.success,
                "error_message": c.error_message,
                "duration_ms": c.duration_ms,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in calls
        ],
    }
