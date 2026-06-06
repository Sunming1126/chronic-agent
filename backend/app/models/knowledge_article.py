"""知识库文章模型"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func

from ..database.base import Base


class ArticleCategory(Base):
    """文章分类（支持树形结构）"""
    __tablename__ = "article_categories"

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("article_categories.id"), nullable=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=True, unique=True)
    icon = Column(String(50), nullable=True)
    sort_order = Column(Integer, default=0)
    article_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())

    children = relationship(
        "ArticleCategory",
        backref=backref("parent", remote_side="ArticleCategory.id"),
        lazy="selectin",
    )
    articles = relationship("KnowledgeArticle", back_populates="category", lazy="selectin")

    def __repr__(self):
        return f"<ArticleCategory(id={self.id}, name={self.name})>"


class KnowledgeArticle(Base):
    """知识库文章"""
    __tablename__ = "knowledge_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category_id = Column(Integer, ForeignKey("article_categories.id"), nullable=True)
    content_type = Column(String(20), default="rich_text")  # rich_text/video/image
    content = Column(Text, nullable=True)                    # HTML content
    summary = Column(String(500), nullable=True)
    cover_image = Column(String(500), nullable=True)         # URL
    video_url = Column(String(500), nullable=True)
    tags = Column(JSON, nullable=True)                       # list of tag strings
    disease_types = Column(JSON, nullable=True)              # list: diabetes/hypertension/both
    read_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    is_published = Column(Boolean, default=False)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    category = relationship("ArticleCategory", back_populates="articles", lazy="selectin")

    def __repr__(self):
        return f"<KnowledgeArticle(id={self.id}, title={self.title})>"
