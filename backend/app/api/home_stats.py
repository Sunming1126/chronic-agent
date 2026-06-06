"""首页统计API - 增强版"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func, desc, case, and_
from datetime import datetime, timedelta

from ..database.base import get_db
from ..models.user import User
from ..models.alert import Alert
from ..models.chat_history import ChatHistory
from ..models.follow_up import FollowUpPlan
from ..models.notification import Notification
from ..models.system_event import SystemEvent

router = APIRouter(prefix="/api/home", tags=["首页"])


@router.get("/stats")
def get_home_stats(db: Session = Depends(get_db)):
    """首页统计数据 - 增强版"""
    now = datetime.now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)
    week_ago = today - timedelta(days=7)

    # ===== 基础统计 =====
    user_count = db.query(sa_func.count(User.id)).scalar() or 0
    alert_today = db.query(sa_func.count(Alert.id)).filter(Alert.created_at >= today).scalar() or 0
    alert_yesterday = db.query(sa_func.count(Alert.id)).filter(
        and_(Alert.created_at >= yesterday, Alert.created_at < today)
    ).scalar() or 0
    chat_count = db.query(sa_func.count(ChatHistory.id)).scalar() or 0
    chat_today = db.query(sa_func.count(ChatHistory.id)).filter(ChatHistory.created_at >= today).scalar() or 0
    followup_active = db.query(sa_func.count(FollowUpPlan.id)).filter(FollowUpPlan.status == "active").scalar() or 0

    # 未处理预警
    alert_unhandled = db.query(sa_func.count(Alert.id)).filter(Alert.is_handled == False).scalar() or 0

    # ===== 预警严重度分布 =====
    severity_rows = db.query(
        Alert.severity, sa_func.count(Alert.id)
    ).filter(Alert.created_at >= week_ago).group_by(Alert.severity).all()
    severity_dist = {row[0]: row[1] for row in severity_rows}

    # ===== 近7天预警趋势 =====
    alert_trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        next_day = day + timedelta(days=1)
        cnt = db.query(sa_func.count(Alert.id)).filter(
            and_(Alert.created_at >= day, Alert.created_at < next_day)
        ).scalar() or 0
        alert_trend.append({"date": day.strftime("%m-%d"), "count": cnt})

    # ===== 最近预警 (5条) =====
    recent_alerts = db.query(Alert).order_by(desc(Alert.created_at)).limit(5).all()
    alerts_list = [{
        "id": a.id,
        "title": a.title,
        "severity": a.severity,
        "alert_type": a.alert_type,
        "is_handled": a.is_handled,
        "created_at": a.created_at.strftime("%m-%d %H:%M") if a.created_at else "",
    } for a in recent_alerts]

    # ===== 待办随访 (即将到期的5条) =====
    upcoming_followups = db.query(FollowUpPlan).filter(
        FollowUpPlan.status == "active",
        FollowUpPlan.next_follow_date != None
    ).order_by(FollowUpPlan.next_follow_date).limit(5).all()
    followup_list = [{
        "id": f.id,
        "plan_name": f.plan_name,
        "risk_level": f.risk_level,
        "next_follow_date": f.next_follow_date.strftime("%Y-%m-%d") if f.next_follow_date else "",
        "completed_visits": f.completed_visits,
        "total_visits": f.total_visits,
        "progress": round(f.completed_visits / f.total_visits * 100) if f.total_visits else 0,
    } for f in upcoming_followups]

    # ===== 近期系统事件 (8条) =====
    recent_events = db.query(SystemEvent).order_by(desc(SystemEvent.created_at)).limit(8).all()
    events_list = [{
        "id": e.id,
        "event_type": e.event_type,
        "source": e.source,
        "result": e.result,
        "created_at": e.created_at.strftime("%m-%d %H:%M") if e.created_at else "",
    } for e in recent_events]

    # ===== 预警类型分布 =====
    type_rows = db.query(
        Alert.alert_type, sa_func.count(Alert.id)
    ).filter(Alert.created_at >= week_ago).group_by(Alert.alert_type).all()
    type_dist = {row[0]: row[1] for row in type_rows}

    return {
        "data": {
            "stats": [
                {
                    "label": "管理患者", "value": f"{user_count:,}", "icon": "User", "color": "#6366f1",
                    "sub": f"总计 {user_count} 人",
                },
                {
                    "label": "今日预警", "value": str(alert_today), "icon": "Bell", "color": "#f59e0b",
                    "sub": f"昨日 {alert_yesterday}",
                    "trend": alert_today - alert_yesterday,
                },
                {
                    "label": "AI对话", "value": f"{chat_count:,}", "icon": "ChatDotRound", "color": "#10b981",
                    "sub": f"今日 +{chat_today}",
                },
                {
                    "label": "随访任务", "value": str(followup_active), "icon": "Notebook", "color": "#ef4444",
                    "sub": f"进行中",
                },
            ],
            "alert_unhandled": alert_unhandled,
            "severity_dist": {
                "critical": severity_dist.get("critical", 0),
                "warning": severity_dist.get("warning", 0),
                "info": severity_dist.get("info", 0),
            },
            "alert_type_dist": type_dist,
            "alert_trend": alert_trend,
            "recent_alerts": alerts_list,
            "upcoming_followups": followup_list,
            "recent_events": events_list,
            "notices": [
                {"tag": "通知", "type": "", "title": "系统已升级至v2.0版本", "date": "2026-03-01"},
                {"tag": "重要", "type": "danger", "title": "新增中医治未病指导模块", "date": "2026-02-28"},
                {"tag": "更新", "type": "success", "title": "体检档案管理功能上线", "date": "2026-02-25"},
                {"tag": "新增", "type": "warning", "title": "AI智能推送规则引擎上线", "date": "2026-02-20"},
            ],
            "quick_stats": {
                "total_alerts_week": sum(severity_dist.values()),
                "chat_today": chat_today,
                "user_count": user_count,
            },
        }
    }
