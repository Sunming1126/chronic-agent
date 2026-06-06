"""随访任务配置与任务实例模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class FollowUpTaskConfig(Base):
    """随访任务配置模板"""
    __tablename__ = "followup_task_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    disease_type = Column(String(50), nullable=False)
    follow_type = Column(String(30), nullable=False)  # 电话/上门/在线/门诊
    frequency = Column(String(30), default="每月")  # 每周/每两周/每月/每季度
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assignee_name = Column(String(100))
    patient_count = Column(Integer, default=0)
    status = Column(String(20), default="active")  # active/paused
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<FollowUpTaskConfig(name={self.name}, status={self.status})>"


class FollowUpTaskItem(Base):
    """随访任务实例（从配置自动生成的每日任务）"""
    __tablename__ = "followup_task_items"

    id = Column(Integer, primary_key=True, index=True)
    config_id = Column(Integer, ForeignKey("followup_task_configs.id"), nullable=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_name = Column(String(100))
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    assignee_name = Column(String(100))
    scheduled_date = Column(Date, nullable=False)
    scheduled_time = Column(String(10))  # "08:30"
    priority = Column(String(10), default="中")  # 高/中/低
    status = Column(String(20), default="待处理")  # 待处理/已完成/已逾期
    follow_type = Column(String(30))  # 电话随访/上门随访/在线随访/门诊复查
    plan_id = Column(Integer, ForeignKey("follow_up_plans.id"), nullable=True)
    record_id = Column(Integer, ForeignKey("follow_up_records.id"), nullable=True)
    encounter_id = Column(Integer, ForeignKey("encounters.id"), nullable=True)  # 关联就诊记录
    completed_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<FollowUpTaskItem(patient={self.patient_name}, status={self.status})>"
