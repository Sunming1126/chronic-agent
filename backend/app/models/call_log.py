"""通话记录模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class CallLog(Base):
    """通话记录"""
    __tablename__ = "call_logs"

    id = Column(Integer, primary_key=True, index=True)
    task_item_id = Column(Integer, ForeignKey("followup_task_items.id"), nullable=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_name = Column(String(100))
    phone = Column(String(20))
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    operator_name = Column(String(100))
    call_time = Column(DateTime, nullable=False)
    duration = Column(Integer, default=0)  # 秒
    status = Column(String(20), default="已接通")  # 已接通/未接通/忙线
    remark = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<CallLog(patient={self.patient_name}, status={self.status})>"
