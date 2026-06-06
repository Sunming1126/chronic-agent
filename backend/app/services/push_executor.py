"""推送规则执行引擎 - 让 PushRule 真正运行起来"""

from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import and_

import logging

from ..database.base import SessionLocal
from ..models.smart_push import PushRule, PushRecord, PushTemplate
from ..models.notification import Notification
from ..models.health_data import HealthData
from ..models.follow_up import FollowUpPlan
from ..models.alert import Alert
from ..models.medication import Medication, MedicationLog
from ..models.blacklist import Blacklist
from .ws_manager import ws_manager

logger = logging.getLogger(__name__)


# 条件评估器
CONDITION_EVALUATORS = {
    "no_data": "_eval_no_data",
    "overdue_follow_up": "_eval_overdue_follow_up",
    "alert_unhandled": "_eval_alert_unhandled",
    "medication_missed": "_eval_medication_missed",
    "periodic": "_eval_periodic",
}


class PushExecutor:
    """推送规则执行器"""

    async def execute_rule(self, rule: PushRule, db: Session) -> list:
        """执行单条推送规则，返回匹配的用户ID列表"""
        trigger_config = rule.trigger_config or {}
        trigger_type = trigger_config.get("type", "")

        evaluator_name = CONDITION_EVALUATORS.get(trigger_type)
        if not evaluator_name:
            return []

        evaluator = getattr(self, evaluator_name, None)
        if not evaluator:
            return []

        matched_users = evaluator(db, trigger_config)

        # 过滤黑名单用户
        matched_users = self._filter_blacklisted(db, matched_users)

        # 为匹配的用户创建推送记录和通知
        for user_id in matched_users:
            await self._create_push(db, rule, user_id, trigger_config)

        return matched_users

    def _eval_no_data(self, db: Session, config: dict) -> list:
        """检查N天无数据的用户"""
        days = config.get("days", 3)
        metric = config.get("metric", "")
        cutoff = datetime.now() - timedelta(days=days)

        # 获取所有活跃患者
        active_user_ids = db.query(FollowUpPlan.user_id).filter(
            FollowUpPlan.status == "active"
        ).distinct().all()
        active_user_ids = [uid[0] for uid in active_user_ids]

        matched = []
        for user_id in active_user_ids:
            recent = db.query(HealthData).filter(
                and_(
                    HealthData.user_id == user_id,
                    HealthData.measured_at >= cutoff,
                )
            ).count()
            if recent == 0:
                matched.append(user_id)

        return matched

    def _eval_overdue_follow_up(self, db: Session, config: dict) -> list:
        """检查随访逾期的用户"""
        today = date.today()
        overdue = db.query(FollowUpPlan.user_id).filter(
            and_(
                FollowUpPlan.status == "active",
                FollowUpPlan.next_follow_date != None,
                FollowUpPlan.next_follow_date < today,
            )
        ).distinct().all()
        return [uid[0] for uid in overdue]

    def _eval_alert_unhandled(self, db: Session, config: dict) -> list:
        """检查有未处理预警的用户"""
        hours = config.get("hours", 24)
        cutoff = datetime.now() - timedelta(hours=hours)
        users = db.query(Alert.user_id).filter(
            and_(
                Alert.is_handled == False,
                Alert.created_at < cutoff,
            )
        ).distinct().all()
        return [uid[0] for uid in users]

    def _eval_medication_missed(self, db: Session, config: dict) -> list:
        """检查今日未记录服药的用户"""
        today_start = datetime.now().replace(hour=0, minute=0, second=0)

        # 有活跃用药的用户
        active_med_users = db.query(Medication.user_id).filter(
            Medication.is_active == True
        ).distinct().all()
        active_med_users = [uid[0] for uid in active_med_users]

        matched = []
        for user_id in active_med_users:
            log_count = db.query(MedicationLog).filter(
                and_(
                    MedicationLog.user_id == user_id,
                    MedicationLog.taken_time >= today_start,
                )
            ).count()
            if log_count == 0:
                matched.append(user_id)

        return matched

    def _eval_periodic(self, db: Session, config: dict) -> list:
        """按周期触发（匹配所有活跃患者）"""
        active_user_ids = db.query(FollowUpPlan.user_id).filter(
            FollowUpPlan.status == "active"
        ).distinct().all()
        return [uid[0] for uid in active_user_ids]

    def _filter_blacklisted(self, db: Session, user_ids: list) -> list:
        """过滤掉黑名单中的用户（no_contact / death / refusal 类型）"""
        if not user_ids:
            return user_ids
        blocked_ids = {
            row[0] for row in db.query(Blacklist.patient_id).filter(
                Blacklist.patient_id.in_(user_ids),
                Blacklist.is_active == True,
                Blacklist.type.in_(["death", "no_contact", "refusal"]),
            ).all()
        }
        if blocked_ids:
            logger.info(f"[PushExecutor] filtered {len(blocked_ids)} blacklisted users")
        return [uid for uid in user_ids if uid not in blocked_ids]

    async def _create_push(self, db: Session, rule: PushRule, user_id: int, config: dict):
        """创建推送记录和通知"""
        # 获取模板内容
        content = rule.trigger_condition or ""
        if rule.template_id:
            template = db.query(PushTemplate).filter(PushTemplate.id == rule.template_id).first()
            if template:
                content = template.content or content

        # 创建推送记录
        record = PushRecord(
            receiver_id=user_id,
            content=content,
            channel=rule.channel or "APP",
            status="成功",
            template_id=rule.template_id,
        )
        db.add(record)

        # 创建通知
        notification = Notification(
            user_id=user_id,
            category="system",
            title=rule.name,
            message=content,
            urgency="normal",
            source="system",
        )
        db.add(notification)

        try:
            db.commit()
            # WS 推送
            await ws_manager.send_event(user_id, "notification", notification.to_dict())
        except Exception as e:
            db.rollback()
            logger.error(f"push error for user {user_id}: {e}")


# 全局单例
push_executor = PushExecutor()
