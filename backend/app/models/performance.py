"""绩效考核模型"""

from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.sql import func

from ..database.base import Base


class PerformanceMetric(Base):
    """绩效指标"""
    __tablename__ = "performance_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(Integer, nullable=False, index=True)
    period_type = Column(String(20), nullable=False)        # daily/weekly/monthly/quarterly
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    followup_total = Column(Integer, default=0)
    followup_completed = Column(Integer, default=0)
    followup_completion_rate = Column(Float, default=0)
    call_total = Column(Integer, default=0)
    call_duration_minutes = Column(Float, default=0)
    patients_managed = Column(Integer, default=0)
    alerts_handled = Column(Integer, default=0)
    satisfaction_avg = Column(Float, nullable=True)
    overall_score = Column(Float, nullable=True)
    ranking = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<PerformanceMetric(staff_id={self.staff_id}, period={self.period_type})>"
