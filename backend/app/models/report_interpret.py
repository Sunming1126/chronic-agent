"""体检报告AI解读模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class ReportInterpretation(Base):
    """体检报告AI解读记录"""
    __tablename__ = "report_interpretations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    file_name = Column(String(200))
    file_type = Column(String(20))        # pdf / image / doc
    status = Column(String(20), default="已完成")  # 已完成 / 解读中 / 失败
    summary = Column(Text)                # 一句话摘要
    overall_items = Column(JSON)          # 综合评估项 [{label, value, status}]
    abnormal_items = Column(JSON)         # 异常指标 [{name, value, reference, level, suggestion}]
    ai_summary = Column(JSON)             # AI综合建议 [str]
    ocr_text = Column(Text)               # OCR 识别原始文本
    interpret_time = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
