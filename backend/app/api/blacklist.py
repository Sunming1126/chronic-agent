"""黑名单管理API"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional, List

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.blacklist import Blacklist

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/blacklist", tags=["黑名单管理"])


# ---- Pydantic 模型 ----

class BlacklistCreate(BaseModel):
    patient_id: int
    type: str
    reason: Optional[str] = None
    source: str = "manual"


class BlacklistUpdate(BaseModel):
    type: Optional[str] = None
    reason: Optional[str] = None
    source: Optional[str] = None
    is_active: Optional[bool] = None


class BlacklistBatchItem(BaseModel):
    patient_id: int
    type: str
    reason: Optional[str] = None


# ---- 接口 ----

@router.get("")
def list_blacklist(
    type: Optional[str] = Query(None, description="黑名单类型: death/no_contact/refusal/ai_detected/other"),
    is_active: Optional[bool] = Query(None, description="是否生效"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """黑名单列表（支持类型和状态筛选、分页）"""
    query = db.query(Blacklist)
    if type:
        query = query.filter(Blacklist.type == type)
    if is_active is not None:
        query = query.filter(Blacklist.is_active == is_active)
    total = query.count()
    rows = (
        query
        .order_by(Blacklist.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "type": r.type,
                "reason": r.reason,
                "source": r.source,
                "is_active": r.is_active,
                "created_by": r.created_by,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
                "updated_at": r.updated_at.strftime("%Y-%m-%d %H:%M:%S") if r.updated_at else None,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("")
def add_blacklist(
    data: BlacklistCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """添加黑名单"""
    entry = Blacklist(
        patient_id=data.patient_id,
        type=data.type,
        reason=data.reason,
        source=data.source,
        is_active=True,
        created_by=current_user.id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    logger.info("用户 %s 将患者 %s 加入黑名单, 类型=%s", current_user.id, data.patient_id, data.type)
    return {"success": True, "data": {"id": entry.id}}


@router.put("/{id}")
def update_blacklist(
    id: int,
    data: BlacklistUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新黑名单条目"""
    entry = db.query(Blacklist).filter(Blacklist.id == id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="黑名单记录不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return {"success": True, "message": "更新成功"}


@router.delete("/{id}")
def remove_blacklist(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """移除黑名单（软删除：设置 is_active=False）"""
    entry = db.query(Blacklist).filter(Blacklist.id == id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="黑名单记录不存在")
    entry.is_active = False
    db.commit()
    logger.info("用户 %s 将黑名单记录 %s 设为失效", current_user.id, id)
    return {"success": True, "message": "已移除"}


@router.post("/batch-import")
def batch_import(
    items: List[BlacklistBatchItem],
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """批量导入黑名单"""
    created_ids = []
    for item in items:
        entry = Blacklist(
            patient_id=item.patient_id,
            type=item.type,
            reason=item.reason,
            source="manual",
            is_active=True,
            created_by=current_user.id,
        )
        db.add(entry)
        db.flush()
        created_ids.append(entry.id)
    db.commit()
    logger.info("用户 %s 批量导入 %d 条黑名单", current_user.id, len(created_ids))
    return {"success": True, "data": {"count": len(created_ids), "ids": created_ids}}


@router.get("/check/{patient_id}")
def check_blacklist(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """检查患者是否在黑名单中"""
    entries = (
        db.query(Blacklist)
        .filter(Blacklist.patient_id == patient_id, Blacklist.is_active == True)
        .all()
    )
    return {
        "data": {
            "is_blacklisted": len(entries) > 0,
            "entries": [
                {
                    "id": e.id,
                    "type": e.type,
                    "reason": e.reason,
                    "source": e.source,
                    "created_at": e.created_at.strftime("%Y-%m-%d %H:%M:%S") if e.created_at else None,
                }
                for e in entries
            ],
        }
    }


@router.get("/stats")
def blacklist_stats(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """黑名单分类统计"""
    rows = (
        db.query(
            Blacklist.type,
            sa_func.count(Blacklist.id).label("count"),
        )
        .filter(Blacklist.is_active == True)
        .group_by(Blacklist.type)
        .all()
    )
    total = sum(r.count for r in rows)
    return {
        "data": {
            "total": total,
            "by_type": [{"type": r.type, "count": r.count} for r in rows],
        }
    }
