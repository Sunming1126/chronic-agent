"""自定义宣教材料模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func

from ..database.base import Base


class CustomEduMaterial(Base):
    """自定义宣教材料（文件上传类）"""
    __tablename__ = "custom_edu_materials"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    file_name = Column(String(300), nullable=True)
    file_type = Column(String(20), nullable=True)       # PDF/Word/图片/视频/音频
    file_size = Column(String(50), nullable=True)        # e.g. "2.4 MB"
    file_path = Column(String(500), nullable=True)       # 存储路径
    status = Column(String(20), default="审核中")         # 审核中/已发布/已驳回
    reject_reason = Column(Text, nullable=True)
    uploader = Column(String(50), nullable=True)
    uploader_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "description": self.description,
            "fileName": self.file_name,
            "fileType": self.file_type,
            "fileSize": self.file_size,
            "filePath": self.file_path,
            "status": self.status,
            "rejectReason": self.reject_reason,
            "uploader": self.uploader,
            "uploaderId": self.uploader_id,
            "uploadTime": self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else None,
            "updatedAt": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else None,
        }
