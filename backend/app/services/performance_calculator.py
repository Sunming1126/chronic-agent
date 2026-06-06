"""绩效指标计算服务"""

import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func

logger = logging.getLogger(__name__)


class PerformanceCalculator:
    """定期计算员工绩效指标"""

    def calculate(self, db: Session, staff_id: int, period_type: str,
                  period_start: datetime, period_end: datetime) -> dict:
        """计算单个员工在指定周期内的绩效指标"""
        from ..models.performance import PerformanceMetric
        from ..models.follow_up import FollowUpRecord, FollowUpPlan
        from ..models.call_log import CallLog
        from ..models.alert import Alert

        # 随访完成情况
        followup_total = db.query(sa_func.count(FollowUpPlan.id)).filter(
            FollowUpPlan.doctor_id == staff_id,
            FollowUpPlan.created_at.between(period_start, period_end),
        ).scalar() or 0

        followup_completed = db.query(sa_func.count(FollowUpRecord.id)).filter(
            FollowUpRecord.doctor_id == staff_id,
            FollowUpRecord.created_at.between(period_start, period_end),
        ).scalar() or 0

        completion_rate = (followup_completed / followup_total * 100) if followup_total > 0 else 0

        # 通话统计
        call_total = db.query(sa_func.count(CallLog.id)).filter(
            CallLog.caller_id == staff_id,
            CallLog.created_at.between(period_start, period_end),
        ).scalar() or 0

        call_duration = db.query(sa_func.coalesce(sa_func.sum(CallLog.duration), 0)).filter(
            CallLog.caller_id == staff_id,
            CallLog.created_at.between(period_start, period_end),
        ).scalar() or 0

        # 预警处理
        alerts_handled = db.query(sa_func.count(Alert.id)).filter(
            Alert.assigned_to == staff_id,
            Alert.is_handled == True,
            Alert.updated_at.between(period_start, period_end),
        ).scalar() or 0

        # 管理患者数
        patients_managed = db.query(sa_func.count(sa_func.distinct(FollowUpPlan.user_id))).filter(
            FollowUpPlan.doctor_id == staff_id,
            FollowUpPlan.status == "active",
        ).scalar() or 0

        # 综合评分 (加权计算)
        overall_score = min(100, (
            completion_rate * 0.4 +
            min(100, call_total * 2) * 0.2 +
            min(100, alerts_handled * 5) * 0.2 +
            min(100, patients_managed * 1) * 0.2
        ))

        # 查找或创建记录
        metric = db.query(PerformanceMetric).filter(
            PerformanceMetric.staff_id == staff_id,
            PerformanceMetric.period_type == period_type,
            PerformanceMetric.period_start == period_start,
        ).first()

        if not metric:
            metric = PerformanceMetric(
                staff_id=staff_id,
                period_type=period_type,
                period_start=period_start,
                period_end=period_end,
            )
            db.add(metric)

        metric.followup_total = followup_total
        metric.followup_completed = followup_completed
        metric.followup_completion_rate = round(completion_rate, 1)
        metric.call_total = call_total
        metric.call_duration_minutes = round(call_duration / 60, 1)
        metric.patients_managed = patients_managed
        metric.alerts_handled = alerts_handled
        metric.overall_score = round(overall_score, 1)

        db.commit()
        db.refresh(metric)

        logger.info("绩效计算完成: staff_id=%d, period=%s, score=%.1f",
                     staff_id, period_type, overall_score)

        return {
            "staff_id": staff_id,
            "period_type": period_type,
            "overall_score": metric.overall_score,
            "followup_completion_rate": metric.followup_completion_rate,
        }

    def calculate_rankings(self, db: Session, period_type: str,
                           period_start: datetime) -> None:
        """计算排名"""
        from ..models.performance import PerformanceMetric

        metrics = db.query(PerformanceMetric).filter(
            PerformanceMetric.period_type == period_type,
            PerformanceMetric.period_start == period_start,
        ).order_by(PerformanceMetric.overall_score.desc()).all()

        for i, m in enumerate(metrics, 1):
            m.ranking = i
        db.commit()

        logger.info("绩效排名更新完成: period=%s, count=%d", period_type, len(metrics))


# 全局单例
performance_calculator = PerformanceCalculator()
