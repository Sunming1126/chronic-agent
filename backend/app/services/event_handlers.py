"""事件处理器 - 事件到动作的绑定"""

from datetime import datetime
from sqlalchemy.orm import Session

from ..database.base import SessionLocal
from ..models.system_event import SystemEvent
from ..models.notification import Notification
from ..models.ai_preference import AiPreference
from .event_bus import (
    event_bus,
    EVENT_HEALTH_DATA_CREATED,
    EVENT_ALERT_CREATED,
    EVENT_FOLLOW_UP_OVERDUE,
    EVENT_FOLLOW_UP_UPCOMING,
    EVENT_ALERT_UNHANDLED,
    EVENT_PUSH_TRIGGERED,
    EVENT_DAILY_SUMMARY,
    EVENT_NOTIFICATION_CREATED,
)
from .ws_manager import ws_manager


def _check_preference(user_id: int, feature: str) -> bool:
    """检查用户是否启用了某项 AI 自动驱动功能
    feature: daily_summary / measurement_reminder / medication_reminder /
             education_push / follow_up_reminder / alert_escalation / proactive_chat
    """
    db = SessionLocal()
    try:
        pref = db.query(AiPreference).filter(AiPreference.user_id == user_id).first()
        if not pref:
            return True  # 无偏好记录时默认全部开启
        if not pref.auto_drive_enabled:
            return False  # 总开关关闭
        return getattr(pref, feature, True)
    except Exception:
        return True  # 查询失败时不阻断功能
    finally:
        db.close()


def _log_event(event_type: str, source: str, target_user_id: int = None,
               payload: dict = None, result: str = "success", error_message: str = None):
    """记录事件到审计日志"""
    db = SessionLocal()
    try:
        clean_payload = {k: v for k, v in (payload or {}).items() if not k.startswith("_")}
        event = SystemEvent(
            event_type=event_type,
            source=source,
            target_user_id=target_user_id,
            payload=clean_payload,
            result=result,
            error_message=error_message,
        )
        db.add(event)
        db.commit()
    except Exception as e:
        print(f"[EventHandler] log error: {e}")
        db.rollback()
    finally:
        db.close()


def _create_notification(user_id: int, category: str, title: str, message: str,
                         urgency: str = "normal", source: str = "system",
                         action: dict = None) -> Notification:
    """创建通知并持久化"""
    db = SessionLocal()
    try:
        notification = Notification(
            user_id=user_id,
            category=category,
            title=title,
            message=message,
            urgency=urgency,
            source=source,
            action=action,
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification
    except Exception as e:
        print(f"[EventHandler] create notification error: {e}")
        db.rollback()
        return None
    finally:
        db.close()


async def on_health_data_created(payload: dict):
    """健康数据创建后 → 检查预警"""
    user_id = payload.get("user_id")
    metric_type = payload.get("metric_type")
    value = payload.get("value")
    source_data_id = payload.get("source_data_id")

    if not all([user_id, metric_type, value]):
        return

    db = SessionLocal()
    try:
        from .alert_engine import check_and_create_alerts
        alerts = check_and_create_alerts(db, user_id, metric_type, value, source_data_id)
        if alerts:
            print(f"[EventHandler] created {len(alerts)} alerts for user {user_id}")
            # Phase 3: 严重异常时触发完整工作流
            has_emergency = any(a.severity == "emergency" for a in alerts)
            if has_emergency:
                try:
                    from .workflow_engine import workflow_engine
                    await workflow_engine.execute("abnormal_data_response", {
                        "user_id": user_id,
                        "metric_type": metric_type,
                        "value": value,
                        "event_type": f"{metric_type}_abnormal",
                    })
                except Exception as we:
                    print(f"[EventHandler] workflow error: {we}")
    except Exception as e:
        print(f"[EventHandler] on_health_data_created error: {e}")
    finally:
        db.close()

    _log_event(EVENT_HEALTH_DATA_CREATED, "event_handler", target_user_id=user_id, payload=payload)


async def on_alert_created(payload: dict):
    """预警创建后 → 创建通知 + WS 推送"""
    user_id = payload.get("user_id")
    alert_data = payload.get("alert_data", {})

    if not user_id:
        return

    # 创建持久化通知
    notification = _create_notification(
        user_id=user_id,
        category="alert",
        title=alert_data.get("title", "新预警"),
        message=alert_data.get("message", ""),
        urgency="critical" if alert_data.get("severity") == "emergency" else "high",
        source="system",
        action={"type": "navigate", "path": "/alerts"},
    )

    try:
        ws_data = {"alert": alert_data}
        if notification:
            ws_data["notification"] = notification.to_dict()
        await ws_manager.send_event(user_id, "new_alert", ws_data)
        print(f"[EventHandler] pushed alert to user {user_id} via WS")
    except Exception as e:
        print(f"[EventHandler] on_alert_created WS error: {e}")

    _log_event(EVENT_ALERT_CREATED, "event_handler", target_user_id=user_id, payload=payload)


async def on_follow_up_overdue(payload: dict):
    """随访逾期 → AI 审查 + 创建通知 + WS 推送"""
    user_id = payload.get("user_id")
    plan_name = payload.get("plan_name", "")
    days_overdue = payload.get("days_overdue", 0)

    if not user_id:
        return

    if not _check_preference(user_id, "follow_up_reminder"):
        return

    urgency = "high" if days_overdue > 7 else "normal"
    title = f"随访逾期提醒: {plan_name}"
    message = f"随访计划「{plan_name}」已逾期 {days_overdue} 天，请尽快安排随访。"

    # Phase 2: AI 审查患者
    try:
        from ..agent.system_invoker import SystemAgentInvoker
        result = await SystemAgentInvoker().review_patient(
            user_id=user_id,
            trigger="overdue_follow_up",
            context=payload,
        )
        if result.get("summary"):
            message = result["summary"]
        if result.get("risk_level") in ("critical", "high"):
            urgency = result["risk_level"]
    except Exception as e:
        print(f"[EventHandler] AI review failed for follow-up: {e}")

    # 创建持久化通知
    notification = _create_notification(
        user_id=user_id,
        category="follow_up",
        title=title,
        message=message,
        urgency=urgency,
        source="agent",
        action={"type": "navigate", "path": "/followup-records"},
    )

    try:
        ws_data = {
            "title": title,
            "message": message,
            "urgency": urgency,
            "plan_id": payload.get("plan_id"),
        }
        if notification:
            ws_data["notification_id"] = notification.id
        await ws_manager.send_event(user_id, "notification", ws_data)
        print(f"[EventHandler] follow-up overdue notification sent to user {user_id}")
    except Exception as e:
        print(f"[EventHandler] on_follow_up_overdue error: {e}")


async def on_follow_up_upcoming(payload: dict):
    """随访即将到来 → 提前提醒"""
    user_id = payload.get("user_id")
    plan_name = payload.get("plan_name", "")
    days_until = payload.get("days_until", 0)

    if not user_id:
        return

    if not _check_preference(user_id, "follow_up_reminder"):
        return

    title = f"随访提醒: {plan_name}"
    message = f"随访计划「{plan_name}」将在 {days_until} 天后进行，请提前做好准备。"

    _create_notification(
        user_id=user_id,
        category="follow_up",
        title=title,
        message=message,
        urgency="low",
        source="system",
        action={"type": "navigate", "path": "/followup-records"},
    )

    try:
        await ws_manager.send_event(user_id, "notification", {
            "title": title,
            "message": message,
            "urgency": "low",
            "plan_id": payload.get("plan_id"),
        })
    except Exception as e:
        print(f"[EventHandler] on_follow_up_upcoming error: {e}")


async def on_alert_unhandled(payload: dict):
    """预警升级 → AI 分析 + 通知管理医生"""
    user_id = payload.get("user_id")
    escalation_level = payload.get("escalation_level", 0)
    title = payload.get("title", "")

    if not user_id:
        return

    if not _check_preference(user_id, "alert_escalation"):
        return

    urgency_map = {0: "normal", 1: "high", 2: "critical"}
    urgency = urgency_map.get(escalation_level, "high")
    escalation_title = f"预警升级 (Lv{escalation_level}): {title}"
    message = payload.get("message", "")

    # Phase 2: AI 分析预警
    try:
        from ..agent.system_invoker import SystemAgentInvoker
        result = await SystemAgentInvoker().review_patient(
            user_id=user_id,
            trigger="alert_escalation",
            context=payload,
        )
        if result.get("summary"):
            message = result["summary"]
    except Exception as e:
        print(f"[EventHandler] AI review failed for alert escalation: {e}")

    _create_notification(
        user_id=user_id,
        category="alert",
        title=escalation_title,
        message=message,
        urgency=urgency,
        source="agent",
        action={"type": "navigate", "path": "/alerts"},
    )

    try:
        await ws_manager.send_event(user_id, "notification", {
            "title": escalation_title,
            "message": message,
            "urgency": urgency,
            "alert_id": payload.get("alert_id"),
            "hours_unhandled": payload.get("hours_unhandled"),
        })
        print(f"[EventHandler] alert escalated for user {user_id}, level={escalation_level}")
    except Exception as e:
        print(f"[EventHandler] on_alert_unhandled error: {e}")


async def on_push_triggered(payload: dict):
    """推送规则触发 → 创建推送记录"""
    rule_id = payload.get("rule_id")
    rule_name = payload.get("rule_name", "")

    print(f"[EventHandler] push rule triggered: {rule_name} (id={rule_id})")
    _log_event(EVENT_PUSH_TRIGGERED, "event_handler", payload=payload)


async def on_daily_summary(payload: dict):
    """每日巡检结果处理 → AI 生成简报 + 通知"""
    user_id = payload.get("user_id")
    needs_attention = payload.get("needs_attention", False)

    if not user_id or not needs_attention:
        return

    if not _check_preference(user_id, "daily_summary"):
        return

    data_count = payload.get("data_count", 0)
    alert_count = payload.get("alert_count", 0)
    unhandled = payload.get("unhandled_alert_count", 0)

    # 基础消息
    parts = []
    if data_count == 0:
        parts.append("昨日无健康数据录入")
    if alert_count > 0:
        parts.append(f"昨日产生 {alert_count} 条预警")
    if unhandled > 0:
        parts.append(f"当前有 {unhandled} 条未处理预警")
    message = "；".join(parts) + "。请关注。"
    urgency = "high" if unhandled > 2 else "normal"

    # Phase 2: AI 生成个性化简报
    try:
        from ..agent.system_invoker import SystemAgentInvoker
        result = await SystemAgentInvoker().review_patient(
            user_id=user_id,
            trigger="daily_summary",
            context=payload,
        )
        if result.get("summary"):
            message = result["summary"]
        if result.get("risk_level") in ("critical", "high"):
            urgency = result["risk_level"]
    except Exception as e:
        print(f"[EventHandler] AI daily summary failed: {e}")

    # 创建通知
    _create_notification(
        user_id=user_id,
        category="system",
        title="每日健康巡检",
        message=message,
        urgency=urgency,
        source="agent",
        action={"type": "navigate", "path": "/home"},
    )

    try:
        await ws_manager.send_event(user_id, "notification", {
            "title": "每日健康巡检",
            "message": message,
            "urgency": urgency,
            "date": payload.get("date"),
        })

        # 同时发送主动消息到 Chat Widget（检查 proactive_chat 偏好）
        if _check_preference(user_id, "proactive_chat"):
            await ws_manager.send_event(user_id, "proactive_message", {
                "content": f"早上好！这是您的每日健康简报：\n\n{message}",
                "source": "agent",
            })
    except Exception as e:
        print(f"[EventHandler] on_daily_summary error: {e}")


def register_all_handlers():
    """注册所有事件处理器"""
    event_bus.subscribe(EVENT_HEALTH_DATA_CREATED, on_health_data_created)
    event_bus.subscribe(EVENT_ALERT_CREATED, on_alert_created)
    event_bus.subscribe(EVENT_FOLLOW_UP_OVERDUE, on_follow_up_overdue)
    event_bus.subscribe(EVENT_FOLLOW_UP_UPCOMING, on_follow_up_upcoming)
    event_bus.subscribe(EVENT_ALERT_UNHANDLED, on_alert_unhandled)
    event_bus.subscribe(EVENT_PUSH_TRIGGERED, on_push_triggered)
    event_bus.subscribe(EVENT_DAILY_SUMMARY, on_daily_summary)
    print(f"[EventHandler] registered {len(event_bus.handler_count)} event types")
