"""定时任务 - 由 APScheduler 驱动"""

import logging
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..database.base import SessionLocal
from ..models.alert import Alert
from ..models.follow_up import FollowUpPlan
from ..models.smart_push import PushRule, PushRecord
from ..models.system_event import SystemEvent
from ..models.ai_preference import AiPreference
from ..models.blacklist import Blacklist
from .event_bus import (
    event_bus,
    EVENT_FOLLOW_UP_OVERDUE,
    EVENT_FOLLOW_UP_UPCOMING,
    EVENT_ALERT_UNHANDLED,
    EVENT_PUSH_TRIGGERED,
    EVENT_DAILY_SUMMARY,
)

logger = logging.getLogger(__name__)


def _is_blacklisted(db: Session, user_id: int) -> bool:
    """检查用户是否在黑名单中（death/no_contact/refusal）"""
    return db.query(Blacklist.id).filter(
        Blacklist.patient_id == user_id,
        Blacklist.is_active == True,
        Blacklist.type.in_(["death", "no_contact", "refusal"]),
    ).first() is not None


def _user_enabled(db: Session, user_id: int, feature: str) -> bool:
    """检查用户是否启用了指定的 AI 自动驱动功能"""
    pref = db.query(AiPreference).filter(AiPreference.user_id == user_id).first()
    if not pref:
        return True  # 无偏好记录时默认启用
    if not pref.auto_drive_enabled:
        return False
    return getattr(pref, feature, True)


def _log_event(db: Session, event_type: str, source: str,
               target_user_id: int = None, payload: dict = None,
               result: str = "success", error_message: str = None):
    """记录事件到审计日志"""
    event = SystemEvent(
        event_type=event_type,
        source=source,
        target_user_id=target_user_id,
        payload=payload,
        result=result,
        error_message=error_message,
    )
    db.add(event)
    db.commit()


async def check_overdue_follow_ups():
    """检查逾期随访 - 每小时执行"""
    logger.info(f"[Scheduler] checking overdue follow-ups at {datetime.now()}")
    db = SessionLocal()
    try:
        today = date.today()
        overdue_plans = db.query(FollowUpPlan).filter(
            and_(
                FollowUpPlan.status == "active",
                FollowUpPlan.next_follow_date != None,
                FollowUpPlan.next_follow_date < today,
            )
        ).all()

        for plan in overdue_plans:
            if _is_blacklisted(db, plan.user_id):
                continue
            if not _user_enabled(db, plan.user_id, "follow_up_reminder"):
                continue
            days_overdue = (today - plan.next_follow_date).days
            payload = {
                "plan_id": plan.id,
                "user_id": plan.user_id,
                "plan_name": plan.plan_name,
                "disease_type": plan.disease_type,
                "next_follow_date": str(plan.next_follow_date),
                "days_overdue": days_overdue,
            }
            await event_bus.publish(EVENT_FOLLOW_UP_OVERDUE, payload)
            _log_event(db, EVENT_FOLLOW_UP_OVERDUE, "scheduler",
                       target_user_id=plan.user_id, payload=payload)

        # 检查即将到来的随访（3天内）
        upcoming_date = today + timedelta(days=3)
        upcoming_plans = db.query(FollowUpPlan).filter(
            and_(
                FollowUpPlan.status == "active",
                FollowUpPlan.next_follow_date != None,
                FollowUpPlan.next_follow_date >= today,
                FollowUpPlan.next_follow_date <= upcoming_date,
            )
        ).all()

        for plan in upcoming_plans:
            if _is_blacklisted(db, plan.user_id):
                continue
            if not _user_enabled(db, plan.user_id, "follow_up_reminder"):
                continue
            days_until = (plan.next_follow_date - today).days
            payload = {
                "plan_id": plan.id,
                "user_id": plan.user_id,
                "plan_name": plan.plan_name,
                "next_follow_date": str(plan.next_follow_date),
                "days_until": days_until,
            }
            await event_bus.publish(EVENT_FOLLOW_UP_UPCOMING, payload)

        logger.info(f"[Scheduler] found {len(overdue_plans)} overdue, {len(upcoming_plans)} upcoming follow-ups")

    except Exception as e:
        logger.error(f"[Scheduler] check_overdue_follow_ups error: {e}")
        _log_event(db, EVENT_FOLLOW_UP_OVERDUE, "scheduler",
                   result="error", error_message=str(e))
    finally:
        db.close()


async def escalate_unhandled_alerts():
    """升级未处理预警 - 每30分钟执行
    紧急预警 > 2小时未处理 → 升级
    警告预警 > 24小时未处理 → 升级
    """
    logger.info(f"[Scheduler] escalating unhandled alerts at {datetime.now()}")
    db = SessionLocal()
    try:
        now = datetime.now()
        # 紧急预警 > 2小时
        emergency_cutoff = now - timedelta(hours=2)
        emergency_alerts = db.query(Alert).filter(
            and_(
                Alert.severity == "emergency",
                Alert.is_handled == False,
                Alert.created_at < emergency_cutoff,
                Alert.escalation_level < 2,
            )
        ).all()

        # 警告预警 > 24小时
        warning_cutoff = now - timedelta(hours=24)
        warning_alerts = db.query(Alert).filter(
            and_(
                Alert.severity == "warning",
                Alert.is_handled == False,
                Alert.created_at < warning_cutoff,
                Alert.escalation_level < 1,
            )
        ).all()

        escalated = 0
        for alert in emergency_alerts + warning_alerts:
            alert.escalation_level = min(alert.escalation_level + 1, 2)
            alert.escalated_at = now
            escalated += 1

            payload = {
                "alert_id": alert.id,
                "user_id": alert.user_id,
                "alert_type": alert.alert_type,
                "severity": alert.severity,
                "escalation_level": alert.escalation_level,
                "title": alert.title,
                "message": alert.message,
                "hours_unhandled": round((now - alert.created_at).total_seconds() / 3600, 1),
            }
            await event_bus.publish(EVENT_ALERT_UNHANDLED, payload)
            _log_event(db, EVENT_ALERT_UNHANDLED, "scheduler",
                       target_user_id=alert.user_id, payload=payload)

        if escalated > 0:
            db.commit()

        logger.info(f"[Scheduler] escalated {escalated} alerts")

    except Exception as e:
        logger.error(f"[Scheduler] escalate_unhandled_alerts error: {e}")
        db.rollback()
    finally:
        db.close()


async def generate_daily_summaries():
    """每日健康巡检 - 每天8:00执行
    遍历活跃患者，收集昨日数据，标记需关注的
    """
    logger.info(f"[Scheduler] generating daily summaries at {datetime.now()}")
    db = SessionLocal()
    try:
        from ..models import User
        from ..models.health_data import HealthData

        yesterday = date.today() - timedelta(days=1)
        yesterday_start = datetime.combine(yesterday, datetime.min.time())
        yesterday_end = datetime.combine(yesterday, datetime.max.time())

        # 获取活跃患者（有随访计划的）
        active_user_ids = db.query(FollowUpPlan.user_id).filter(
            FollowUpPlan.status == "active"
        ).distinct().all()
        active_user_ids = [uid[0] for uid in active_user_ids]

        for user_id in active_user_ids:
            if _is_blacklisted(db, user_id):
                continue
            if not _user_enabled(db, user_id, "daily_summary"):
                continue
            # 昨日数据量
            data_count = db.query(HealthData).filter(
                and_(
                    HealthData.user_id == user_id,
                    HealthData.measured_at >= yesterday_start,
                    HealthData.measured_at <= yesterday_end,
                )
            ).count()

            # 昨日预警数
            alert_count = db.query(Alert).filter(
                and_(
                    Alert.user_id == user_id,
                    Alert.created_at >= yesterday_start,
                    Alert.created_at <= yesterday_end,
                )
            ).count()

            # 未处理预警数
            unhandled_count = db.query(Alert).filter(
                and_(
                    Alert.user_id == user_id,
                    Alert.is_handled == False,
                )
            ).count()

            payload = {
                "user_id": user_id,
                "date": str(yesterday),
                "data_count": data_count,
                "alert_count": alert_count,
                "unhandled_alert_count": unhandled_count,
                "needs_attention": alert_count > 0 or unhandled_count > 0 or data_count == 0,
            }
            await event_bus.publish(EVENT_DAILY_SUMMARY, payload)

        _log_event(db, EVENT_DAILY_SUMMARY, "scheduler",
                   payload={"patients_checked": len(active_user_ids)})

        logger.info(f"[Scheduler] daily summaries generated for {len(active_user_ids)} patients")

    except Exception as e:
        logger.error(f"[Scheduler] generate_daily_summaries error: {e}")
    finally:
        db.close()


async def execute_push_rules():
    """执行智能推送规则 - 每15分钟执行（Phase 3: 使用 push_executor 实际推送）"""
    logger.info(f"[Scheduler] executing push rules at {datetime.now()}")
    db = SessionLocal()
    try:
        from .push_executor import push_executor
        now = datetime.now()
        rules = db.query(PushRule).filter(PushRule.enabled == True).all()
        total_pushed = 0

        for rule in rules:
            try:
                trigger_config = rule.trigger_config or {}
                trigger_type = trigger_config.get("type", "")

                if not trigger_type:
                    continue

                # 避免重复执行
                min_interval = trigger_config.get("interval_minutes", 60)
                if rule.last_executed_at:
                    elapsed = (now - rule.last_executed_at).total_seconds() / 60
                    if elapsed < min_interval:
                        continue

                # 使用 push_executor 实际执行推送
                matched_users = await push_executor.execute_rule(rule, db)
                total_pushed += len(matched_users)

                # 更新执行时间和次数
                rule.last_executed_at = now
                rule.trigger_count = (rule.trigger_count or 0) + 1

            except Exception as e:
                logger.error(f"[Scheduler] push rule {rule.id} error: {e}")

        db.commit()
        logger.info(f"[Scheduler] executed {len(rules)} push rules, pushed to {total_pushed} users")

    except Exception as e:
        logger.error(f"[Scheduler] execute_push_rules error: {e}")
        db.rollback()
    finally:
        db.close()


async def patient_self_management():
    """患者自管理 - 每天7:30执行
    1. 未测血糖/血压 → 推送测量提醒
    2. 按病种推送个性化宣教
    3. 检查服药计划 → 推送服药提醒
    """
    logger.info(f"[Scheduler] patient self-management at {datetime.now()}")
    db = SessionLocal()
    try:
        from ..models import User
        from .workflow_engine import workflow_engine

        # 获取活跃患者
        active_user_ids = db.query(FollowUpPlan.user_id).filter(
            FollowUpPlan.status == "active"
        ).distinct().all()
        active_user_ids = [uid[0] for uid in active_user_ids]

        for user_id in active_user_ids:
            if _is_blacklisted(db, user_id):
                continue
            # 检查用户总开关
            pref = db.query(AiPreference).filter(AiPreference.user_id == user_id).first()
            if pref and not pref.auto_drive_enabled:
                continue

            user = db.query(User).filter(User.id == user_id).first()
            disease_type = user.disease_type if user else ""

            # 执行患者自管理工作流
            await workflow_engine.execute("patient_self_management", {
                "user_id": user_id,
                "disease_type": disease_type or "",
            })

        _log_event(db, "patient_self_management", "scheduler",
                   payload={"patients_processed": len(active_user_ids)})
        logger.info(f"[Scheduler] self-management done for {len(active_user_ids)} patients")

    except Exception as e:
        logger.error(f"[Scheduler] patient_self_management error: {e}")
    finally:
        db.close()
