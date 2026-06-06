"""Agent 工具调用记录 & 审计日志模型"""

from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime, Float, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class AgentToolCall(Base):
    """工具调用记录"""
    __tablename__ = "agent_tool_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tool_name = Column(String(100), index=True, comment="工具函数名")
    tool_group = Column(String(50), comment="所属工具组")
    user_id = Column(Integer, index=True, comment="调用用户ID")
    session_id = Column(String(100), index=True, comment="会话ID")
    input_params = Column(JSON, comment="输入参数")
    output_summary = Column(String(500), comment="输出摘要")
    success = Column(Boolean, default=True, comment="是否成功")
    error_message = Column(String(500), nullable=True, comment="错误信息")
    duration_ms = Column(Integer, comment="耗时(毫秒)")
    created_at = Column(DateTime, default=func.now(), comment="调用时间")


class AgentAuditLog(Base):
    """Agent 全链路审计日志"""
    __tablename__ = "agent_audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), index=True, comment="会话ID")
    user_id = Column(Integer, index=True, comment="用户ID")
    stage = Column(String(30), index=True, comment="阶段: intent_route|tool_select|tool_exec|navigate|response")
    detail = Column(JSON, comment="详细信息")
    created_at = Column(DateTime, default=func.now(), comment="记录时间")
