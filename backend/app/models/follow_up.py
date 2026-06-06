"""随访管理模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class FollowUpPlan(Base):
    """随访计划"""
    __tablename__ = "follow_up_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_name = Column(String(200), nullable=False)
    disease_type = Column(String(50), nullable=False)
    frequency = Column(String(30), default="quarterly")
    risk_level = Column(String(20))
    next_follow_date = Column(Date)
    total_visits = Column(Integer, default=0)
    completed_visits = Column(Integer, default=0)
    status = Column(String(20), default="active")
    template = Column(JSON)
    path_id = Column(Integer, ForeignKey("followup_paths.id"), nullable=True)
    current_node_id = Column(Integer, ForeignKey("followup_path_nodes.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<FollowUpPlan(name={self.plan_name}, status={self.status})>"


class FollowUpRecord(Base):
    """随访记录"""
    __tablename__ = "follow_up_records"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("follow_up_plans.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    visit_date = Column(DateTime, nullable=False)
    visit_type = Column(String(20), default="scheduled")
    visitor = Column(String(100))
    vital_signs = Column(JSON)
    symptoms = Column(JSON)
    lifestyle = Column(JSON)
    medication_review = Column(JSON)
    exam_results = Column(JSON)
    assessment = Column(String(20))
    ai_suggestion = Column(Text)
    next_follow_date = Column(Date)
    encounter_id = Column(Integer, ForeignKey("encounters.id"), nullable=True)  # 关联就诊记录
    task_item_id = Column(Integer, ForeignKey("followup_task_items.id"), nullable=True)
    call_log_id = Column(Integer, ForeignKey("call_logs.id"), nullable=True)
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<FollowUpRecord(plan_id={self.plan_id}, date={self.visit_date})>"
