"""患者标签系统模型"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.base import Base


class TagType(Base):
    """标签分类"""
    __tablename__ = "tag_types"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), nullable=False, unique=True)
    color = Column(String(20), default="#409EFF")
    icon = Column(String(50), nullable=True)
    is_system = Column(Boolean, default=False)          # 系统标签不可删除
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())

    # 关联
    tags = relationship("PatientTag", back_populates="type")

    def __repr__(self):
        return f"<TagType(name={self.name})>"


class PatientTag(Base):
    """患者标签"""
    __tablename__ = "patient_tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    type_id = Column(Integer, ForeignKey("tag_types.id"), nullable=True)
    color = Column(String(20), default="#409EFF")
    description = Column(String(200), nullable=True)
    auto_rule = Column(JSON, nullable=True)             # 自动打标条件, e.g. {"condition": "blood_glucose > 10", "frequency": "daily"}
    patient_count = Column(Integer, default=0)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # 关联
    type = relationship("TagType", back_populates="tags")

    def __repr__(self):
        return f"<PatientTag(name={self.name})>"


class PatientTagMap(Base):
    """患者-标签关联"""
    __tablename__ = "patient_tag_map"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, nullable=False, index=True)
    tag_id = Column(Integer, ForeignKey("patient_tags.id"), nullable=False)
    tagged_at = Column(DateTime, default=func.now())
    tagged_by = Column(Integer, nullable=True)          # 操作人

    __table_args__ = (
        Index("ix_patient_tag_map_tag_id", "tag_id"),
    )

    def __repr__(self):
        return f"<PatientTagMap(patient={self.patient_id}, tag={self.tag_id})>"
