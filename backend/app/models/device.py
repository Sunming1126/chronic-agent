"""设备管理模型"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class Device(Base):
    """用户绑定设备"""
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    device_type = Column(String(30), nullable=False)
    device_name = Column(String(100), nullable=False)
    device_sn = Column(String(100), unique=True, nullable=False)
    brand = Column(String(50))
    status = Column(String(20), default="bound")
    last_sync_at = Column(DateTime)
    bind_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<Device(name={self.device_name}, sn={self.device_sn})>"
