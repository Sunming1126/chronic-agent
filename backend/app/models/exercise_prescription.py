"""运动处方模型"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Text, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class ExercisePrescription(Base):
    """运动处方"""
    __tablename__ = "exercise_prescriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_type = Column(String(50))    # 快走 / 慢跑 / 游泳 / 骑车 / 太极拳 / 瑜伽 / 抗阻训练
    duration = Column(Integer)            # 建议时长(分钟)
    frequency = Column(String(50))        # 每天1次 / 每周3次 / 每周5次 / 隔天1次
    intensity = Column(String(20))        # 低 / 中 / 高
    calories_burned = Column(Float)       # 预估消耗热量
    status = Column(String(20), default="执行中")   # 执行中 / 已完成 / 待开始 / 已暂停
    notes = Column(Text)
    last_exercise_date = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
