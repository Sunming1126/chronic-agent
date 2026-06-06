"""Agent 工具与工具组与技能模型"""

from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, SmallInteger,
    ForeignKey, Text, Table, UniqueConstraint, JSON,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.base import Base


# ── 技能-工具 多对多关联表 ──
agent_skill_tools = Table(
    "agent_skill_tools",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("skill_id", Integer, ForeignKey("agent_skills.id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", Integer, ForeignKey("agent_tools.id", ondelete="CASCADE"), nullable=False),
    Column("sort_order", Integer, default=0, comment="排序"),
    UniqueConstraint("skill_id", "tool_id", name="uq_skill_tool"),
)


class AgentToolGroup(Base):
    """Agent 工具分组"""
    __tablename__ = "agent_tool_groups"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, comment="分组编码")
    name = Column(String(100), nullable=False, comment="显示名称")
    description = Column(String(500), comment="分组描述")
    icon = Column(String(100), comment="Element Plus 图标名")
    is_universal = Column(Boolean, default=False, comment="是否为通用工具组")
    sort_order = Column(Integer, default=0, comment="排序")
    status = Column(SmallInteger, default=1, comment="0=禁用 1=启用")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    tools = relationship("AgentTool", back_populates="group", lazy="selectin")

    def __repr__(self):
        return f"<AgentToolGroup(id={self.id}, code={self.code})>"


class AgentTool(Base):
    """Agent 工具"""
    __tablename__ = "agent_tools"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, comment="工具函数名")
    display_name = Column(String(100), nullable=False, comment="中文显示名")
    description = Column(Text, comment="工具描述")
    parameters = Column(Text, comment="参数说明 JSON")
    group_id = Column(Integer, ForeignKey("agent_tool_groups.id", ondelete="SET NULL"), nullable=True)
    sort_order = Column(Integer, default=0, comment="组内排序")
    allowed_roles = Column(JSON, default=list, comment="允许使用的角色列表，空=所有角色可用")
    status = Column(SmallInteger, default=1, comment="0=禁用 1=启用")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    group = relationship("AgentToolGroup", back_populates="tools", lazy="selectin")
    skills = relationship("AgentSkill", secondary=agent_skill_tools, back_populates="tools", lazy="selectin")

    def __repr__(self):
        return f"<AgentTool(id={self.id}, name={self.name})>"


class AgentSkill(Base):
    """Agent 技能 — 介于 Agent 和 Tool 之间的领域技能层"""
    __tablename__ = "agent_skills"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, comment="技能编码")
    name = Column(String(100), nullable=False, comment="显示名称")
    description = Column(String(500), comment="技能描述")
    icon = Column(String(100), comment="Element Plus 图标名")
    system_prompt = Column(Text, comment="该技能的系统提示词")
    guidance_text = Column(Text, comment="领域指导词（附加到对话中）")
    group_codes = Column(JSON, comment="关联的 Group codes 列表")
    is_universal = Column(Boolean, default=False, comment="是否为通用技能（始终激活）")
    sort_order = Column(Integer, default=0, comment="排序")
    status = Column(SmallInteger, default=1, comment="0=禁用 1=启用")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    tools = relationship("AgentTool", secondary=agent_skill_tools, back_populates="skills", lazy="selectin")

    def __repr__(self):
        return f"<AgentSkill(id={self.id}, code={self.code})>"
