"""通知模型 - 独立于 Alert，用于 UI 通知"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class Notification(Base):
    """通知记录"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("sys_users.id"), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    # category: alert / follow_up / education / medication / system / agent
    title = Column(String(200), nullable=False)
    message = Column(Text)
    urgency = Column(String(20), default="normal")  # low / normal / high / critical
    action = Column(JSON)  # {"type":"navigate","path":"/follow-up"} 或 {"type":"chat","message":"xxx"}
    source = Column(String(30), default="system")  # system / agent / doctor
    is_read = Column(Boolean, default=False)
    is_dismissed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now(), index=True)

    def __repr__(self):
        return f"<Notification(category={self.category}, title={self.title[:20]})>"

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "category": self.category,
            "title": self.title,
            "message": self.message,
            "urgency": self.urgency,
            "action": self.action,
            "source": self.source,
            "is_read": self.is_read,
            "is_dismissed": self.is_dismissed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
