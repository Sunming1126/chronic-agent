"""健康教育API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional

from ..database.base import get_db
from ..models.intervention import HealthEducation

router = APIRouter(prefix="/api/education", tags=["健康教育"])


# --- Pydantic 模型 ---

class EducationPushRequest(BaseModel):
    user_id: int
    title: str
    content: str
    category: Optional[str] = None  # disease_knowledge / diet / exercise / medication / lifestyle
    pushed_by: Optional[str] = None  # system / doctor / health_manager


# --- 辅助函数 ---

def _education_to_dict(e: HealthEducation) -> dict:
    return {
        "id": e.id,
        "user_id": e.user_id,
        "title": e.title,
        "content": e.content,
        "category": e.category,
        "pushed_by": e.pushed_by,
        "is_read": e.is_read,
        "created_at": e.created_at.strftime("%Y-%m-%d %H:%M:%S") if e.created_at else None,
    }


# --- API 路由 ---

@router.post("/push")
def push_education(data: EducationPushRequest, db: Session = Depends(get_db)):
    """推送健康教育内容"""
    education = HealthEducation(
        user_id=data.user_id,
        title=data.title,
        content=data.content,
        category=data.category,
        pushed_by=data.pushed_by or "system",
    )
    db.add(education)
    db.commit()
    db.refresh(education)
    return {"success": True, "data": _education_to_dict(education)}


@router.get("/{user_id}")
def get_education_list(user_id: int, category: Optional[str] = None, is_read: Optional[bool] = None, db: Session = Depends(get_db)):
    """获取健康教育内容列表"""
    query = db.query(HealthEducation).filter(HealthEducation.user_id == user_id)
    if category:
        query = query.filter(HealthEducation.category == category)
    if is_read is not None:
        query = query.filter(HealthEducation.is_read == is_read)
    items = query.order_by(desc(HealthEducation.created_at)).all()
    return {"data": [_education_to_dict(e) for e in items]}


@router.put("/{education_id}/read")
def mark_as_read(education_id: int, db: Session = Depends(get_db)):
    """标记健康教育内容已读"""
    education = db.query(HealthEducation).filter(HealthEducation.id == education_id).first()
    if not education:
        raise HTTPException(status_code=404, detail="健康教育内容不存在")
    education.is_read = True
    db.commit()
    return {"success": True, "message": "已标记为已读"}
