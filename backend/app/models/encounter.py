"""就诊记录模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func
import enum

from ..database.base import Base


class EncounterType(str, enum.Enum):
    """就诊类型"""
    OUTPATIENT = "outpatient"  # 门诊
    INPATIENT = "inpatient"    # 住院
    EXAM = "exam"              # 体检


class EncounterStatus(str, enum.Enum):
    """就诊状态"""
    SCHEDULED = "scheduled"    # 已预约
    IN_PROGRESS = "in_progress"  # 进行中
    COMPLETED = "completed"    # 已完成
    CANCELLED = "cancelled"    # 已取消


class Encounter(Base):
    """就诊记录 - 记录患者每一次门诊/住院/体检"""
    __tablename__ = "encounters"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    encounter_type = Column(String(20), nullable=False, index=True)  # outpatient/inpatient/exam
    encounter_date = Column(DateTime, nullable=False)

    # 就诊基本信息
    department = Column(String(100))     # 科室
    doctor_name = Column(String(100))    # 接诊医生
    diagnosis = Column(Text)             # 诊断
    summary = Column(Text)               # 就诊摘要

    # 类型特有字段（JSON 存储差异化数据）
    # 住院: {"admit_date", "discharge_date", "bed_no", "inpatient_no"}
    # 门诊: {"chief_complaint", "prescription"}
    # 体检: {"package_name", "exam_report_id"}
    detail = Column(JSON, nullable=True)

    status = Column(String(20), default=EncounterStatus.COMPLETED.value)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Encounter(id={self.id}, type={self.encounter_type}, user_id={self.user_id})>"
