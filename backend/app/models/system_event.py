"""系统事件审计日志模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class SystemEvent(Base):
    """事件审计日志 - 记录所有系统事件"""
    __tablename__ = "system_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    source = Column(String(100))  # scheduler / api / agent / event_handler
    target_user_id = Column(Integer, index=True)
    payload = Column(JSON)
    result = Column(String(50))  # success / error / skipped
    error_message = Column(Text)
    created_at = Column(DateTime, default=func.now(), index=True)

    def __repr__(self):
        return f"<SystemEvent(type={self.event_type}, source={self.source})>"
