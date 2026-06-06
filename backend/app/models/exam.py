"""体检档案模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..database.base import Base


class ExamReport(Base):
    """体检报告"""
    __tablename__ = "exam_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    encounter_id = Column(Integer, ForeignKey("encounters.id"), nullable=True)  # 关联就诊记录
    report_no = Column(String(100))
    exam_date = Column(DateTime)
    exam_type = Column(String(50))
    overview = Column(Text)
    advice = Column(Text)
    status = Column(String(20), default="已完成")  # 待上传/已完成
    created_at = Column(DateTime, default=func.now())

    details = relationship("ExamDetail", back_populates="report", lazy="selectin")

    def __repr__(self):
        return f"<ExamReport(id={self.id}, report_no={self.report_no})>"


class ExamDetail(Base):
    """体检明细项"""
    __tablename__ = "exam_details"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("exam_reports.id"), nullable=False)
    item_code = Column(String(50))
    item_name = Column(String(100))
    item_result = Column(String(500))
    reference_range = Column(String(200))
    is_abnormal = Column(Integer, default=0)
    unit = Column(String(50))
    check_doctor = Column(String(100))
    check_time = Column(DateTime)

    report = relationship("ExamReport", back_populates="details")

    def __repr__(self):
        return f"<ExamDetail(id={self.id}, item={self.item_name})>"
