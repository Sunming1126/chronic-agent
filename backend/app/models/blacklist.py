"""黑名单模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func

from ..database.base import Base


class Blacklist(Base):
    """黑名单记录"""
    __tablename__ = "blacklists"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, nullable=False, index=True)
    type = Column(String(30), nullable=False)           # death/no_contact/refusal/ai_detected/other
    reason = Column(Text, nullable=True)
    source = Column(String(20), default="manual")       # manual/system/ai
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Blacklist(id={self.id}, patient_id={self.patient_id}, type={self.type})>"
