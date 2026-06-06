"""会话级状态：追踪当前操作的患者、待完成动作、已收集参数"""

from sqlalchemy import Column, Integer, String, JSON, DateTime
from datetime import datetime

from ..database import Base


class ChatSessionState(Base):
    __tablename__ = "chat_session_states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    operator_id = Column(Integer, nullable=False, comment="操作者ID（医生/管理师）")
    patient_id = Column(Integer, nullable=True, comment="当前操作的患者ID")
    patient_name = Column(String(50), nullable=True, comment="当前患者姓名（冗余，方便注入上下文）")
    pending_action = Column(String(50), nullable=True, comment="待完成的工具动作，如 manage_encounter")
    collected_params = Column(JSON, nullable=True, comment="多轮对话中已收集的参数")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
