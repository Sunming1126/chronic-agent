"""心理健康模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func

from ..database.base import Base


class MentalAssessment(Base):
    """心理评估记录"""
    __tablename__ = "mental_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    name = Column(String(200))            # 量表名称
    type = Column(String(50))             # 抑郁评估 / 焦虑评估 / 压力评估 / 睡眠评估
    question_count = Column(Integer)
    status = Column(String(20), default="未完成")  # 已完成 / 未完成
    score = Column(Integer)
    max_score = Column(Integer)
    risk_level = Column(String(20))       # 轻度 / 中度 / 重度
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=func.now())


class MentalArticle(Base):
    """心理健康文章"""
    __tablename__ = "mental_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(50))         # 焦虑管理 / 情绪调节 / 睡眠改善 / 压力应对 / 正念冥想
    summary = Column(Text)
    content = Column(Text)
    author = Column(String(100))
    cover_color = Column(String(200))
    read_count = Column(Integer, default=0)
    publish_date = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())


class MentalIntervention(Base):
    """心理干预记录"""
    __tablename__ = "mental_interventions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    title = Column(String(200))
    level = Column(String(20))            # 紧急 / 重要 / 一般
    content = Column(Text)
    method = Column(String(100))          # 干预方式
    operator = Column(String(100))        # 执行人
    follow_up = Column(Boolean, default=False)
    intervention_time = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
