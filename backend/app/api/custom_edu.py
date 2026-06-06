"""自定义宣教材料 API"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc
from pydantic import BaseModel
from typing import Optional

from ..database.base import get_db
from ..models.custom_edu import CustomEduMaterial
from ..api.auth import get_current_user

router = APIRouter(prefix="/api/custom-edu", tags=["custom-edu"])


class MaterialCreate(BaseModel):
    title: str
    category: Optional[str] = None
    description: Optional[str] = None
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    file_size: Optional[str] = None


class MaterialUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None


# ---------- 列表 ----------
@router.get("/materials")
def list_materials(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    file_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    q = db.query(CustomEduMaterial).order_by(CustomEduMaterial.created_at.desc())
    if keyword:
        q = q.filter(CustomEduMaterial.title.ilike(f"%{keyword}%"))
    if status:
        q = q.filter(CustomEduMaterial.status == status)
    if file_type:
        q = q.filter(CustomEduMaterial.file_type == file_type)
    items = q.all()
    return {"data": [m.to_dict() for m in items]}


# ---------- 详情 ----------
@router.get("/materials/{material_id}")
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = db.query(CustomEduMaterial).filter(CustomEduMaterial.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="材料不存在")
    return {"data": m.to_dict()}


# ---------- 新增 ----------
@router.post("/materials")
def create_material(
    body: MaterialCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = CustomEduMaterial(
        title=body.title,
        category=body.category,
        description=body.description,
        file_name=body.file_name,
        file_type=body.file_type,
        file_size=body.file_size,
        status="审核中",
        uploader=getattr(current_user, "real_name", None) or getattr(current_user, "username", "未知"),
        uploader_id=current_user.id,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"data": m.to_dict()}


# ---------- 编辑 ----------
@router.put("/materials/{material_id}")
def update_material(
    material_id: int,
    body: MaterialUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = db.query(CustomEduMaterial).filter(CustomEduMaterial.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="材料不存在")
    if body.title is not None:
        m.title = body.title
    if body.category is not None:
        m.category = body.category
    if body.description is not None:
        m.description = body.description
    db.commit()
    db.refresh(m)
    return {"data": m.to_dict()}


# ---------- 审核通过 ----------
@router.post("/materials/{material_id}/approve")
def approve_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = db.query(CustomEduMaterial).filter(CustomEduMaterial.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="材料不存在")
    m.status = "已发布"
    db.commit()
    return {"data": m.to_dict()}


# ---------- 驳回 ----------
@router.post("/materials/{material_id}/reject")
def reject_material(
    material_id: int,
    reason: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = db.query(CustomEduMaterial).filter(CustomEduMaterial.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="材料不存在")
    m.status = "已驳回"
    m.reject_reason = reason
    db.commit()
    return {"data": m.to_dict()}


# ---------- 删除 ----------
@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    m = db.query(CustomEduMaterial).filter(CustomEduMaterial.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="材料不存在")
    db.delete(m)
    db.commit()
    return {"message": "删除成功"}


# ---------- 统计 ----------
@router.get("/stats")
def material_stats(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    total = db.query(sqlfunc.count(CustomEduMaterial.id)).scalar() or 0
    published = db.query(sqlfunc.count(CustomEduMaterial.id)).filter(CustomEduMaterial.status == "已发布").scalar() or 0
    pending = db.query(sqlfunc.count(CustomEduMaterial.id)).filter(CustomEduMaterial.status == "审核中").scalar() or 0
    rejected = db.query(sqlfunc.count(CustomEduMaterial.id)).filter(CustomEduMaterial.status == "已驳回").scalar() or 0
    return {"total": total, "published": published, "pending": pending, "rejected": rejected}
