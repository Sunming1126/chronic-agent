"""知识库API"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, func as sa_func
from pydantic import BaseModel
from typing import Optional, List

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.knowledge_article import ArticleCategory, KnowledgeArticle

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


# ---- Pydantic 模型 ----

class CategoryCreate(BaseModel):
    parent_id: Optional[int] = None
    name: str
    code: Optional[str] = None
    icon: Optional[str] = None
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    parent_id: Optional[int] = None
    name: Optional[str] = None
    code: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = None


class ArticleCreate(BaseModel):
    title: str
    category_id: Optional[int] = None
    content_type: str = "rich_text"
    content: Optional[str] = None
    summary: Optional[str] = None
    cover_image: Optional[str] = None
    video_url: Optional[str] = None
    tags: Optional[List[str]] = None
    disease_types: Optional[List[str]] = None
    is_published: bool = False


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    category_id: Optional[int] = None
    content_type: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    cover_image: Optional[str] = None
    video_url: Optional[str] = None
    tags: Optional[List[str]] = None
    disease_types: Optional[List[str]] = None


class ArticleBatchItem(BaseModel):
    title: str
    category_id: Optional[int] = None
    content_type: str = "rich_text"
    content: Optional[str] = None
    summary: Optional[str] = None
    tags: Optional[List[str]] = None
    disease_types: Optional[List[str]] = None
    is_published: bool = False


# ---- 辅助函数 ----

def _category_to_dict(cat: ArticleCategory) -> dict:
    return {
        "id": cat.id,
        "parent_id": cat.parent_id,
        "name": cat.name,
        "code": cat.code,
        "icon": cat.icon,
        "sort_order": cat.sort_order,
        "article_count": cat.article_count,
        "created_at": cat.created_at.strftime("%Y-%m-%d %H:%M:%S") if cat.created_at else None,
    }


def _category_tree(cat: ArticleCategory) -> dict:
    """递归构建分类树"""
    node = _category_to_dict(cat)
    node["children"] = [_category_tree(c) for c in (cat.children or [])]
    return node


def _article_to_dict(a: KnowledgeArticle, include_content: bool = False) -> dict:
    d = {
        "id": a.id,
        "title": a.title,
        "category_id": a.category_id,
        "content_type": a.content_type,
        "summary": a.summary,
        "cover_image": a.cover_image,
        "video_url": a.video_url,
        "tags": a.tags,
        "disease_types": a.disease_types,
        "read_count": a.read_count,
        "like_count": a.like_count,
        "is_published": a.is_published,
        "created_by": a.created_by,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
        "updated_at": a.updated_at.strftime("%Y-%m-%d %H:%M:%S") if a.updated_at else None,
    }
    if include_content:
        d["content"] = a.content
    if a.category:
        d["category_name"] = a.category.name
    return d


# ---- 统计接口 ----

@router.get("/stats")
def knowledge_stats(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """知识库统计概览"""
    from datetime import datetime, timedelta
    total = db.query(sa_func.count(KnowledgeArticle.id)).scalar() or 0
    published = db.query(sa_func.count(KnowledgeArticle.id)).filter(
        KnowledgeArticle.is_published == True
    ).scalar() or 0
    total_reads = db.query(sa_func.coalesce(sa_func.sum(KnowledgeArticle.read_count), 0)).scalar()
    week_ago = datetime.now() - timedelta(days=7)
    week_new = db.query(sa_func.count(KnowledgeArticle.id)).filter(
        KnowledgeArticle.created_at >= week_ago
    ).scalar() or 0
    return {
        "totalArticles": total,
        "publishedCount": published,
        "totalReads": total_reads,
        "weekNew": week_new,
    }


# ---- 分类接口 ----

@router.get("/categories")
def list_categories(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取分类树（嵌套结构）"""
    roots = (
        db.query(ArticleCategory)
        .filter(ArticleCategory.parent_id == None)
        .order_by(ArticleCategory.sort_order, ArticleCategory.id)
        .all()
    )
    return {"data": [_category_tree(r) for r in roots]}


@router.post("/categories")
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建分类"""
    if data.parent_id:
        parent = db.query(ArticleCategory).filter(ArticleCategory.id == data.parent_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="父分类不存在")
    cat = ArticleCategory(
        parent_id=data.parent_id,
        name=data.name,
        code=data.code,
        icon=data.icon,
        sort_order=data.sort_order,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    logger.info("用户 %s 创建知识库分类: %s", current_user.id, data.name)
    return {"success": True, "data": _category_to_dict(cat)}


@router.put("/categories/{id}")
def update_category(
    id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新分类"""
    cat = db.query(ArticleCategory).filter(ArticleCategory.id == id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(cat, field, value)
    db.commit()
    db.refresh(cat)
    return {"success": True, "data": _category_to_dict(cat)}


@router.delete("/categories/{id}")
def delete_category(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除分类（如果有文章则不允许删除）"""
    cat = db.query(ArticleCategory).filter(ArticleCategory.id == id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="分类不存在")
    article_count = db.query(KnowledgeArticle).filter(KnowledgeArticle.category_id == id).count()
    if article_count > 0:
        raise HTTPException(status_code=400, detail=f"该分类下有 {article_count} 篇文章，无法删除")
    # 检查是否有子分类
    child_count = db.query(ArticleCategory).filter(ArticleCategory.parent_id == id).count()
    if child_count > 0:
        raise HTTPException(status_code=400, detail=f"该分类下有 {child_count} 个子分类，无法删除")
    db.delete(cat)
    db.commit()
    logger.info("用户 %s 删除知识库分类: id=%s", current_user.id, id)
    return {"success": True, "message": "删除成功"}


# ---- 文章接口 ----

@router.get("/articles")
def list_articles(
    category_id: Optional[int] = Query(None, description="分类ID"),
    disease_type: Optional[str] = Query(None, description="疾病类型"),
    is_published: Optional[bool] = Query(None, description="是否已发布"),
    keyword: Optional[str] = Query(None, description="标题关键词"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """文章列表（支持筛选和分页）"""
    query = db.query(KnowledgeArticle)
    if category_id is not None:
        query = query.filter(KnowledgeArticle.category_id == category_id)
    if disease_type:
        # disease_types 是 JSON 数组，用 contains 查询
        query = query.filter(KnowledgeArticle.disease_types.contains([disease_type]))
    if is_published is not None:
        query = query.filter(KnowledgeArticle.is_published == is_published)
    if keyword:
        query = query.filter(KnowledgeArticle.title.ilike(f"%{keyword}%"))

    total = query.count()
    rows = (
        query
        .order_by(KnowledgeArticle.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [_article_to_dict(a) for a in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/articles")
def create_article(
    data: ArticleCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建文章"""
    article = KnowledgeArticle(
        title=data.title,
        category_id=data.category_id,
        content_type=data.content_type,
        content=data.content,
        summary=data.summary,
        cover_image=data.cover_image,
        video_url=data.video_url,
        tags=data.tags,
        disease_types=data.disease_types,
        is_published=data.is_published,
        created_by=current_user.id,
    )
    db.add(article)
    db.flush()

    # 更新分类文章计数
    if data.category_id:
        cat = db.query(ArticleCategory).filter(ArticleCategory.id == data.category_id).first()
        if cat:
            cat.article_count = (cat.article_count or 0) + 1

    db.commit()
    db.refresh(article)
    logger.info("用户 %s 创建知识库文章: %s", current_user.id, data.title)
    return {"success": True, "data": {"id": article.id}}


@router.get("/articles/{id}")
def get_article(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取文章详情（自动增加阅读量）"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    article.read_count = (article.read_count or 0) + 1
    db.commit()
    db.refresh(article)
    return {"data": _article_to_dict(article, include_content=True)}


@router.put("/articles/{id}")
def update_article(
    id: int,
    data: ArticleUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新文章"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    old_category_id = article.category_id
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(article, field, value)

    # 如果分类变更，更新计数
    new_category_id = article.category_id
    if old_category_id != new_category_id:
        if old_category_id:
            old_cat = db.query(ArticleCategory).filter(ArticleCategory.id == old_category_id).first()
            if old_cat and old_cat.article_count and old_cat.article_count > 0:
                old_cat.article_count -= 1
        if new_category_id:
            new_cat = db.query(ArticleCategory).filter(ArticleCategory.id == new_category_id).first()
            if new_cat:
                new_cat.article_count = (new_cat.article_count or 0) + 1

    db.commit()
    db.refresh(article)
    return {"success": True, "data": _article_to_dict(article, include_content=True)}


@router.delete("/articles/{id}")
def delete_article(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除文章"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    # 更新分类计数
    if article.category_id:
        cat = db.query(ArticleCategory).filter(ArticleCategory.id == article.category_id).first()
        if cat and cat.article_count and cat.article_count > 0:
            cat.article_count -= 1
    db.delete(article)
    db.commit()
    logger.info("用户 %s 删除知识库文章: id=%s", current_user.id, id)
    return {"success": True, "message": "删除成功"}


@router.post("/articles/{id}/publish")
def publish_article(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """发布文章"""
    article = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    if article.is_published:
        return {"success": True, "message": "文章已处于发布状态"}
    article.is_published = True
    db.commit()
    logger.info("用户 %s 发布文章: id=%s, title=%s", current_user.id, id, article.title)
    return {"success": True, "message": "发布成功"}


# ---- 搜索与推荐 ----

@router.get("/search")
def search_articles(
    keyword: str = Query(..., min_length=1, description="搜索关键词"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """全文搜索（标题 + 内容 + 标签）"""
    pattern = f"%{keyword}%"
    query = db.query(KnowledgeArticle).filter(
        or_(
            KnowledgeArticle.title.ilike(pattern),
            KnowledgeArticle.content.ilike(pattern),
            KnowledgeArticle.tags.cast(str).ilike(pattern),
        )
    )
    total = query.count()
    rows = (
        query
        .order_by(KnowledgeArticle.read_count.desc(), KnowledgeArticle.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [_article_to_dict(a) for a in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/recommend")
def recommend_articles(
    disease_type: Optional[str] = Query(None, description="疾病类型: diabetes/hypertension/both"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """AI推荐文章（按疾病类型，返回阅读量最高的 top 5 已发布文章）"""
    query = db.query(KnowledgeArticle).filter(KnowledgeArticle.is_published == True)
    if disease_type:
        query = query.filter(KnowledgeArticle.disease_types.contains([disease_type]))
    rows = (
        query
        .order_by(KnowledgeArticle.read_count.desc(), KnowledgeArticle.like_count.desc())
        .limit(5)
        .all()
    )
    return {"data": [_article_to_dict(a) for a in rows]}


# ---- 批量导入 ----

@router.post("/batch-import")
def batch_import_articles(
    items: List[ArticleBatchItem],
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """批量导入文章"""
    created_ids = []
    category_deltas: dict[int, int] = {}

    for item in items:
        article = KnowledgeArticle(
            title=item.title,
            category_id=item.category_id,
            content_type=item.content_type,
            content=item.content,
            summary=item.summary,
            tags=item.tags,
            disease_types=item.disease_types,
            is_published=item.is_published,
            created_by=current_user.id,
        )
        db.add(article)
        db.flush()
        created_ids.append(article.id)
        if item.category_id:
            category_deltas[item.category_id] = category_deltas.get(item.category_id, 0) + 1

    # 批量更新分类文章计数
    for cat_id, delta in category_deltas.items():
        cat = db.query(ArticleCategory).filter(ArticleCategory.id == cat_id).first()
        if cat:
            cat.article_count = (cat.article_count or 0) + delta

    db.commit()
    logger.info("用户 %s 批量导入 %d 篇知识库文章", current_user.id, len(created_ids))
    return {"success": True, "data": {"count": len(created_ids), "ids": created_ids}}
