"""健康目标模型"""

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class HealthGoal(Base):
    """健康目标"""
    __tablename__ = "health_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    patient_profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=True)
    category = Column(String(50), nullable=False)  # blood_glucose/blood_pressure/weight/exercise/diet/medication
    title = Column(String(200), nullable=False)  # 目标标题
    description = Column(String(500))  # 详细描述
    target_value = Column(String(100))  # 目标值（如"<7.0"、">=150min"）
    current_value = Column(String(100))  # 当前值
    unit = Column(String(50))  # 单位
    start_date = Column(Date)
    target_date = Column(Date)  # 目标达成日期
    status = Column(String(20), default="active")  # active/achieved/failed/paused
    progress = Column(Float, default=0)  # 进度百分比 0-100
    ai_suggestions = Column(Text)  # AI建议
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<HealthGoal(title={self.title}, status={self.status})>"
