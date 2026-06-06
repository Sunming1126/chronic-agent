"""重点人群模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class KeyPopulationRecord(Base):
    """重点人群记录"""
    __tablename__ = "key_population_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)  # 关联 users 表（可选）
    name = Column(String(100), nullable=False)
    age = Column(Integer)
    gender = Column(String(10))
    crowd_name = Column(String(100))  # 人群分类名称
    risk_level = Column(String(20), default="中风险")  # 高风险/中风险/低风险
    mgmt_status = Column(String(30), default="常规管理")  # 规范管理/加强管理/常规管理/专案管理
    tags = Column(JSON, default=list)  # 标签如["高血压","糖尿病"]
    categories = Column(JSON, default=list)  # 分类如["hypertension","diabetes"]
    last_visit_date = Column(Date, nullable=True)
    enrollment_date = Column(Date, nullable=True)
    status = Column(Integer, default=1)  # 1=active
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<KeyPopulationRecord(name={self.name}, risk={self.risk_level})>"
