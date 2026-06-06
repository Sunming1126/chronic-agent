"""运动记录模型"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class ExerciseRecord(Base):
    """运动记录"""
    __tablename__ = "exercise_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_type = Column(String(50), nullable=False)  # walking/jogging/swimming/cycling/tai_chi/other
    duration = Column(Integer, nullable=False)  # 时长(分钟)
    intensity = Column(String(20), default="medium")  # low/medium/high
    calories_burned = Column(Float, default=0)  # 估算消耗卡路里
    heart_rate_avg = Column(Integer)  # 平均心率（可选）
    blood_glucose_before = Column(Float)  # 运动前血糖
    blood_glucose_after = Column(Float)  # 运动后血糖
    blood_pressure_before = Column(String(20))  # 运动前血压 "120/80"
    blood_pressure_after = Column(String(20))  # 运动后血压
    exercise_time = Column(DateTime, nullable=False)
    notes = Column(String(500))
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ExerciseRecord(type={self.exercise_type}, duration={self.duration}min)>"
