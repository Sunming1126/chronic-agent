"""满意度调查模型"""

from sqlalchemy import Column, Integer, String, DateTime, Float, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class SatisfactionSurvey(Base):
    """满意度调查"""
    __tablename__ = "satisfaction_surveys"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    questionnaire_id = Column(Integer, nullable=True)       # 关联问卷系统
    target_group = Column(JSON, nullable=True)              # 目标患者筛选条件
    channel = Column(String(20), default="app")             # app/sms/wechat
    schedule_type = Column(String(20), default="once")      # once/recurring
    recurrence_rule = Column(JSON, nullable=True)           # {interval_days, max_times}
    status = Column(String(20), default="draft")            # draft/active/completed/cancelled
    total_sent = Column(Integer, default=0)
    total_responded = Column(Integer, default=0)
    avg_score = Column(Float, nullable=True)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<SatisfactionSurvey(name={self.name}, status={self.status})>"
