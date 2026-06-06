"""健康报告模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class HealthReport(Base):
    """健康报告"""
    __tablename__ = "health_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    report_type = Column(String(20), nullable=False)  # weekly/monthly
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    summary = Column(JSON)  # 各项指标汇总
    glucose_analysis = Column(JSON)  # 血糖分析
    pressure_analysis = Column(JSON)  # 血压分析
    weight_analysis = Column(JSON)  # 体重分析
    medication_adherence = Column(JSON)  # 用药依从性
    abnormal_events = Column(JSON)  # 异常事件列表
    ai_suggestions = Column(Text)  # AI生成的建议
    risk_level = Column(String(20))  # low/medium/high
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<HealthReport(type={self.report_type}, period={self.period_start}~{self.period_end})>"
