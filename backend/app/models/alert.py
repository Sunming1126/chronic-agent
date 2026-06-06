"""智能预警模型"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class Alert(Base):
    """预警记录"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    alert_type = Column(String(30), nullable=False)
    severity = Column(String(20), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text)
    trigger_value = Column(String(100))
    threshold = Column(String(100))
    source_data_id = Column(Integer)
    is_read = Column(Boolean, default=False)
    is_handled = Column(Boolean, default=False)
    handled_by = Column(String(100))
    handled_note = Column(Text)
    escalation_level = Column(Integer, default=0)  # 0=正常 1=升级 2=紧急升级
    escalated_at = Column(DateTime)
    assigned_to = Column(Integer, ForeignKey("sys_users.id"))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Alert(type={self.alert_type}, severity={self.severity})>"


class AlertRule(Base):
    """预警规则"""
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    metric_type = Column(String(30), nullable=False)
    condition = Column(String(20), nullable=False)
    threshold_value = Column(Float, nullable=False)
    severity = Column(String(20), nullable=False, default="warning")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<AlertRule(metric={self.metric_type}, threshold={self.threshold_value})>"
