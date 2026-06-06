"""动态随访路径模型"""

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database.base import Base


class FollowUpPath(Base):
    """随访路径定义"""
    __tablename__ = "followup_paths"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    disease_type = Column(String(30), nullable=True)  # diabetes/hypertension/both
    entry_node_id = Column(Integer, nullable=True)  # 入口节点 ID
    is_default = Column(Boolean, default=False)
    status = Column(String(20), default="draft")  # draft/active/archived
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关联
    nodes = relationship("FollowUpPathNode", back_populates="path", cascade="all, delete-orphan")


class FollowUpPathNode(Base):
    """随访路径节点"""
    __tablename__ = "followup_path_nodes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    path_id = Column(Integer, ForeignKey("followup_paths.id"), nullable=False)
    node_type = Column(String(30), nullable=False)  # start/follow_up/questionnaire/condition/action/end
    label = Column(String(200), nullable=True)
    config = Column(JSON, nullable=True)  # 节点配置（随访类型、问卷ID、条件表达式等）
    next_nodes = Column(JSON, nullable=True)  # [{node_id, condition}]
    position_x = Column(Float, default=0)
    position_y = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.now)

    # 关联
    path = relationship("FollowUpPath", back_populates="nodes")
