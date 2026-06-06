"""饮食记录模型"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class DietRecord(Base):
    """饮食记录"""
    __tablename__ = "diet_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    meal_type = Column(String(20), nullable=False)  # breakfast/lunch/dinner/snack
    food_items = Column(JSON)  # [{"name":"米饭","amount":"150g","calories":174}]
    total_calories = Column(Float, default=0)  # 总卡路里
    total_carbs = Column(Float, default=0)  # 碳水(g)
    total_protein = Column(Float, default=0)  # 蛋白质(g)
    total_fat = Column(Float, default=0)  # 脂肪(g)
    total_sodium = Column(Float, default=0)  # 钠(mg)
    meal_time = Column(DateTime, nullable=False)
    blood_glucose_before = Column(Float)  # 餐前血糖（可选）
    blood_glucose_after = Column(Float)  # 餐后血糖（可选）
    ai_analysis = Column(Text)  # AI分析评价
    notes = Column(String(500))
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<DietRecord(meal_type={self.meal_type}, calories={self.total_calories})>"
