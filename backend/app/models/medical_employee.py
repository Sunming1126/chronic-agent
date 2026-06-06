"""医务人员模型"""

from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from ..database.base import Base


class MedicalEmployee(Base):
    """医务人员"""
    __tablename__ = "medical_employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String(50))
    name = Column(String(100), nullable=False)
    job_title = Column(String(100))
    dept_name = Column(String(100))
    status = Column(Integer, default=1)  # 1=active
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<MedicalEmployee(name={self.name}, title={self.job_title})>"
