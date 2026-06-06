"""群发消息模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.base import Base


class MessageTemplate(Base):
    """消息模板"""
    __tablename__ = "message_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    channel = Column(String(20), nullable=False)            # sms/wechat/app/voice
    type = Column(String(30), nullable=True)                # followup_reminder/health_education/medication_reminder/custom
    content = Column(Text, nullable=False)                  # 支持 {{variable}} 占位符
    variables = Column(JSON, nullable=True)                 # [{name, label, default_value}]
    sms_template_id = Column(String(50), nullable=True)     # 第三方短信模板 ID
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<MessageTemplate(name={self.name}, channel={self.channel})>"


class BatchMessageJob(Base):
    """群发消息任务"""
    __tablename__ = "batch_message_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    template_id = Column(Integer, ForeignKey("message_templates.id"), nullable=True)
    channel = Column(String(20), nullable=False)            # sms/wechat/app/voice
    target_filter = Column(JSON, nullable=True)             # 患者筛选条件
    total_count = Column(Integer, default=0)
    sent_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    schedule_type = Column(String(20), default="immediate") # immediate/scheduled
    scheduled_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="pending")          # pending/sending/completed/cancelled
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    template = relationship("MessageTemplate", lazy="selectin")
    records = relationship("BatchMessageRecord", back_populates="job",
                           cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self):
        return f"<BatchMessageJob(name={self.name}, status={self.status})>"


class BatchMessageRecord(Base):
    """群发消息发送记录"""
    __tablename__ = "batch_message_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("batch_message_jobs.id"), nullable=False)
    patient_id = Column(Integer, nullable=False)
    phone = Column(String(20), nullable=True)
    content = Column(Text, nullable=True)
    channel = Column(String(20), nullable=False)            # sms/wechat/app/voice
    status = Column(String(20), default="pending")          # pending/sent/failed
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())

    job = relationship("BatchMessageJob", back_populates="records")

    def __repr__(self):
        return f"<BatchMessageRecord(job_id={self.job_id}, patient_id={self.patient_id}, status={self.status})>"
