"""效果评估模型"""

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class ControlRateRecord(Base):
    """达标率记录"""
    __tablename__ = "control_rate_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    period_type = Column(String(20), nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    glucose_control = Column(JSON)
    bp_control = Column(JSON)
    hba1c_estimate = Column(Float)
    weight_change = Column(Float)
    medication_adherence = Column(Float)
    exercise_compliance = Column(Float)
    overall_score = Column(Float)
    trend = Column(String(20))
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ControlRateRecord(period={self.period_type}, score={self.overall_score})>"


class Complication(Base):
    """并发症记录"""
    __tablename__ = "complications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    complication_type = Column(String(50), nullable=False)
    name = Column(String(200), nullable=False)
    diagnosed_date = Column(Date)
    severity = Column(String(20))
    status = Column(String(20), default="active")
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Complication(name={self.name}, type={self.complication_type})>"
