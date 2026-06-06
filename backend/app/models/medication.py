"""用药管理模型"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Boolean, ForeignKey, Text, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class Medication(Base):
    """药物信息"""
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)  # 药品名称
    dosage = Column(String(50))  # 剂量（如"500mg"）
    frequency = Column(String(50))  # 频次（如"每日两次"）
    time_slots = Column(JSON)  # 服药时间点 ["08:00", "20:00"]
    purpose = Column(String(200))  # 用途（如"降血糖"）
    start_date = Column(Date)  # 开始服药日期
    end_date = Column(Date)  # 结束日期（可为空=长期）
    is_active = Column(Boolean, default=True)  # 是否在用
    side_effects = Column(String(500))  # 已知副作用
    notes = Column(String(500))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Medication(name={self.name}, dosage={self.dosage})>"


class MedicationLog(Base):
    """服药打卡记录"""
    __tablename__ = "medication_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    medication_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    scheduled_time = Column(DateTime)  # 计划服药时间
    taken_time = Column(DateTime)  # 实际服药时间（为空=未服）
    status = Column(String(20), default="pending")  # taken/missed/skipped/pending
    notes = Column(String(500))
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<MedicationLog(medication_id={self.medication_id}, status={self.status})>"
