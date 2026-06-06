"""语音外呼随访会话模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class VoiceCallSession(Base):
    """语音外呼随访会话"""
    __tablename__ = "voice_call_sessions"

    id = Column(Integer, primary_key=True, index=True)
    call_log_id = Column(Integer, ForeignKey("call_logs.id"), nullable=True)
    patient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    operator_id = Column(Integer, nullable=True)
    plan_id = Column(Integer, ForeignKey("follow_up_plans.id"), nullable=True)

    tccc_session_id = Column(String(200), unique=True, index=True)
    phone = Column(String(20))
    duration = Column(Integer, default=0)  # 秒
    call_status = Column(String(30), default="calling")
    # calling → connected → ended → processing → completed / failed

    record_url = Column(String(500))       # 录音文件 URL
    asr_task_id = Column(String(100))      # ASR 任务 ID
    asr_status = Column(String(30))        # pending/processing/completed/failed
    transcript = Column(Text)              # 转写全文

    extracted_data = Column(JSON)          # LLM 提取的结构化随访数据
    extraction_status = Column(String(30)) # pending/completed/failed
    follow_up_record_id = Column(Integer, ForeignKey("follow_up_records.id"), nullable=True)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<VoiceCallSession(id={self.id}, patient_id={self.patient_id}, status={self.call_status})>"
