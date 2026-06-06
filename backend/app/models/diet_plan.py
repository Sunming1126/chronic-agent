"""饮食方案模型"""

from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class DietPlan(Base):
    """饮食方案"""
    __tablename__ = "diet_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_type = Column(String(50))        # 糖尿病膳食 / 高血压膳食 / 低盐低脂 / 均衡膳食 / 减重膳食 / 老年营养
    calorie_target = Column(Integer)
    carb_ratio = Column(Float)            # 碳水比例 %
    protein_ratio = Column(Float)         # 蛋白比例 %
    fat_ratio = Column(Float)             # 脂肪比例 %
    status = Column(String(20), default="执行中")   # 执行中 / 待调整 / 已暂停 / 已完成
    update_date = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
