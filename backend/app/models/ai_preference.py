"""用户 AI 自动驱动偏好设置"""

from sqlalchemy import Column, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class AiPreference(Base):
    """AI 自动化偏好"""
    __tablename__ = "ai_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("sys_users.id"), unique=True, nullable=False, index=True)

    # 总开关
    auto_drive_enabled = Column(Boolean, default=True)

    # 各项开关
    daily_summary = Column(Boolean, default=True)        # 每日健康巡检
    measurement_reminder = Column(Boolean, default=True)  # 测量提醒
    medication_reminder = Column(Boolean, default=True)   # 服药提醒
    education_push = Column(Boolean, default=True)        # 宣教推送
    follow_up_reminder = Column(Boolean, default=True)    # 随访提醒
    alert_escalation = Column(Boolean, default=True)      # 预警升级通知
    proactive_chat = Column(Boolean, default=True)        # Chat 主动消息

    # 是否已完成引导
    guide_completed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<AiPreference(user_id={self.user_id}, enabled={self.auto_drive_enabled})>"

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "auto_drive_enabled": self.auto_drive_enabled,
            "daily_summary": self.daily_summary,
            "measurement_reminder": self.measurement_reminder,
            "medication_reminder": self.medication_reminder,
            "education_push": self.education_push,
            "follow_up_reminder": self.follow_up_reminder,
            "alert_escalation": self.alert_escalation,
            "proactive_chat": self.proactive_chat,
            "guide_completed": self.guide_completed,
        }
