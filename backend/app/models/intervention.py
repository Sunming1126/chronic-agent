"""三师共管模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class InterventionPlan(Base):
    """干预方案"""
    __tablename__ = "intervention_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=True)
    role = Column(String(30), nullable=False)
    creator_name = Column(String(100))
    plan_type = Column(String(30), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(JSON)
    ai_generated = Column(Boolean, default=False)
    status = Column(String(20), default="draft")
    start_date = Column(Date)
    end_date = Column(Date)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<InterventionPlan(title={self.title}, role={self.role})>"


class HealthEducation(Base):
    """健康教育"""
    __tablename__ = "health_educations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(30))
    pushed_by = Column(String(30))
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<HealthEducation(title={self.title}, category={self.category})>"
