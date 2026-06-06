"""智能推送模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class PushRecord(Base):
    """推送记录"""
    __tablename__ = "push_records"

    id = Column(Integer, primary_key=True, index=True)
    receiver = Column(String(100))
    receiver_id = Column(Integer)
    content = Column(Text)
    channel = Column(String(20))          # 微信 / APP / 短信
    status = Column(String(20))           # 成功 / 失败 / 待发送
    template_id = Column(Integer)
    push_time = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())


class PushTemplate(Base):
    """推送模板"""
    __tablename__ = "push_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(50))             # 监测提醒 / 用药提醒 / 随访通知 / 预警通知 / 健康教育 / 关怀问候
    content = Column(Text)
    used_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())


class PushRule(Base):
    """推送规则"""
    __tablename__ = "push_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    trigger_condition = Column(String(500))
    template_id = Column(Integer)
    template_name = Column(String(100))
    channel = Column(String(20))
    enabled = Column(Boolean, default=True)
    trigger_count = Column(Integer, default=0)
    trigger_config = Column(JSON)  # {"type":"no_data","metric":"blood_glucose","days":3,"interval_minutes":60}
    last_executed_at = Column(DateTime)
    created_at = Column(DateTime, default=func.now())
