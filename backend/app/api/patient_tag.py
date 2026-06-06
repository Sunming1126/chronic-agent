"""患者标签管理 API"""

import logging
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func as sqlfunc
from sqlalchemy.orm import Session

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.patient_tag import TagType, PatientTag, PatientTagMap

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/patient-tag", tags=["患者标签"])


# ━━━━━━━━━━━━ Pydantic 模型 ━━━━━━━━━━━━

class TagTypeCreate(BaseModel):
    name: str
    color: Optional[str] = "#409EFF"
    icon: Optional[str] = None

class TagTypeUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = None

class PatientTagCreate(BaseModel):
    name: str
    type_id: Optional[int] = None
    color: Optional[str] = "#409EFF"
    description: Optional[str] = None
    auto_rule: Optional[dict] = None

class PatientTagUpdate(BaseModel):
    name: Optional[str] = None
    type_id: Optional[int] = None
    color: Optional[str] = None
    description: Optional[str] = None
    auto_rule: Optional[dict] = None

class BatchBindRequest(BaseModel):
    patient_ids: List[int]
    tag_ids: List[int]

class BatchUnbindRequest(BaseModel):
    patient_ids: List[int]
    tag_ids: List[int]


# ━━━━━━━━━━━━ 统计 ━━━━━━━━━━━━

@router.get("/stats")
def tag_stats(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """标签统计概览"""
    total_types = db.query(sqlfunc.count(TagType.id)).scalar() or 0
    total_tags = db.query(sqlfunc.count(PatientTag.id)).scalar() or 0
    total_bindigs = db.query(sqlfunc.count(PatientTagMap.id)).scalar() or 0
    return {"totalTypes": total_types, "totalTags": total_tags, "totalBindings": total_bindigs}


# ━━━━━━━━━━━━ 标签分类 CRUD ━━━━━━━━━━━━

@router.get("/types")
def list_tag_types(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """列出所有标签分类（含标签数量）"""
    rows = (
        db.query(
            TagType,
            sqlfunc.count(PatientTag.id).label("tag_count"),
        )
        .outerjoin(PatientTag, PatientTag.type_id == TagType.id)
        .group_by(TagType.id)
        .order_by(TagType.sort_order, TagType.id)
        .all()
    )
    items = []
    for tt, tag_count in rows:
        items.append({
            "id": tt.id,
            "name": tt.name,
            "color": tt.color,
            "icon": tt.icon,
            "is_system": tt.is_system,
            "sort_order": tt.sort_order,
            "tag_count": tag_count,
            "created_at": tt.created_at.strftime("%Y-%m-%d %H:%M:%S") if tt.created_at else None,
        })
    return {"data": items}


@router.post("/types")
def create_tag_type(
    req: TagTypeCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建标签分类"""
    existing = db.query(TagType).filter(TagType.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="分类名称已存在")
    tt = TagType(name=req.name, color=req.color, icon=req.icon)
    db.add(tt)
    db.commit()
    db.refresh(tt)
    logger.info("标签分类已创建: id=%s name=%s by user=%s", tt.id, tt.name, current_user.id)
    return {
        "data": {
            "id": tt.id,
            "name": tt.name,
            "color": tt.color,
            "icon": tt.icon,
            "is_system": tt.is_system,
            "sort_order": tt.sort_order,
        }
    }


@router.put("/types/{type_id}")
def update_tag_type(
    type_id: int,
    req: TagTypeUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新标签分类"""
    tt = db.query(TagType).filter(TagType.id == type_id).first()
    if not tt:
        raise HTTPException(status_code=404, detail="分类不存在")
    if req.name and req.name != tt.name:
        dup = db.query(TagType).filter(TagType.name == req.name, TagType.id != type_id).first()
        if dup:
            raise HTTPException(status_code=400, detail="分类名称已存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(tt, field, value)
    db.commit()
    db.refresh(tt)
    return {
        "data": {
            "id": tt.id,
            "name": tt.name,
            "color": tt.color,
            "icon": tt.icon,
            "is_system": tt.is_system,
            "sort_order": tt.sort_order,
        }
    }


@router.delete("/types/{type_id}")
def delete_tag_type(
    type_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除标签分类（系统分类不可删，有标签的分类不可删）"""
    tt = db.query(TagType).filter(TagType.id == type_id).first()
    if not tt:
        raise HTTPException(status_code=404, detail="分类不存在")
    if tt.is_system:
        raise HTTPException(status_code=400, detail="系统分类不可删除")
    tag_count = db.query(PatientTag).filter(PatientTag.type_id == type_id).count()
    if tag_count > 0:
        raise HTTPException(status_code=400, detail=f"该分类下还有 {tag_count} 个标签，请先删除标签")
    db.delete(tt)
    db.commit()
    logger.info("标签分类已删除: id=%s by user=%s", type_id, current_user.id)
    return {"message": "删除成功"}


# ━━━━━━━━━━━━ 标签 CRUD ━━━━━━━━━━━━

@router.get("/tags")
def list_tags(
    type_id: Optional[int] = Query(None, description="按分类筛选"),
    keyword: Optional[str] = Query(None, description="按名称搜索"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """列出标签（含患者数量）"""
    q = db.query(PatientTag)
    if type_id is not None:
        q = q.filter(PatientTag.type_id == type_id)
    if keyword:
        q = q.filter(PatientTag.name.ilike(f"%{keyword}%"))
    rows = q.order_by(PatientTag.id.desc()).all()
    items = []
    for tag in rows:
        items.append({
            "id": tag.id,
            "name": tag.name,
            "type_id": tag.type_id,
            "color": tag.color,
            "description": tag.description,
            "auto_rule": tag.auto_rule,
            "patient_count": tag.patient_count or 0,
            "created_by": tag.created_by,
            "created_at": tag.created_at.strftime("%Y-%m-%d %H:%M:%S") if tag.created_at else None,
            "updated_at": tag.updated_at.strftime("%Y-%m-%d %H:%M:%S") if tag.updated_at else None,
        })
    return {"data": items}


@router.post("/tags")
def create_tag(
    req: PatientTagCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建标签"""
    if req.type_id:
        tt = db.query(TagType).filter(TagType.id == req.type_id).first()
        if not tt:
            raise HTTPException(status_code=400, detail="标签分类不存在")
    existing = db.query(PatientTag).filter(PatientTag.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="标签名称已存在")
    tag = PatientTag(
        name=req.name,
        type_id=req.type_id,
        color=req.color,
        description=req.description,
        auto_rule=req.auto_rule,
        created_by=current_user.id,
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)
    logger.info("标签已创建: id=%s name=%s by user=%s", tag.id, tag.name, current_user.id)
    return {
        "data": {
            "id": tag.id,
            "name": tag.name,
            "type_id": tag.type_id,
            "color": tag.color,
            "description": tag.description,
            "auto_rule": tag.auto_rule,
            "patient_count": 0,
        }
    }


@router.put("/tags/{tag_id}")
def update_tag(
    tag_id: int,
    req: PatientTagUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新标签"""
    tag = db.query(PatientTag).filter(PatientTag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    if req.name and req.name != tag.name:
        dup = db.query(PatientTag).filter(PatientTag.name == req.name, PatientTag.id != tag_id).first()
        if dup:
            raise HTTPException(status_code=400, detail="标签名称已存在")
    if req.type_id is not None:
        tt = db.query(TagType).filter(TagType.id == req.type_id).first()
        if not tt:
            raise HTTPException(status_code=400, detail="标签分类不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(tag, field, value)
    db.commit()
    db.refresh(tag)
    return {
        "data": {
            "id": tag.id,
            "name": tag.name,
            "type_id": tag.type_id,
            "color": tag.color,
            "description": tag.description,
            "auto_rule": tag.auto_rule,
            "patient_count": tag.patient_count or 0,
        }
    }


@router.delete("/tags/{tag_id}")
def delete_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除标签（同时移除所有关联关系）"""
    tag = db.query(PatientTag).filter(PatientTag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    removed = db.query(PatientTagMap).filter(PatientTagMap.tag_id == tag_id).delete()
    db.delete(tag)
    db.commit()
    logger.info("标签已删除: id=%s, 移除关联 %d 条, by user=%s", tag_id, removed, current_user.id)
    return {"message": "删除成功", "removed_bindings": removed}


# ━━━━━━━━━━━━ 绑定 / 解绑 ━━━━━━━━━━━━

@router.post("/bindtags")
def batch_bind_tags(
    req: BatchBindRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """批量为患者打标签（跳过已有绑定）"""
    if not req.patient_ids or not req.tag_ids:
        raise HTTPException(status_code=400, detail="patient_ids 和 tag_ids 不能为空")

    # 验证标签存在
    valid_tags = db.query(PatientTag.id).filter(PatientTag.id.in_(req.tag_ids)).all()
    valid_tag_ids = {t.id for t in valid_tags}
    if len(valid_tag_ids) != len(req.tag_ids):
        missing = set(req.tag_ids) - valid_tag_ids
        raise HTTPException(status_code=400, detail=f"标签不存在: {missing}")

    # 查询已存在的绑定
    existing = (
        db.query(PatientTagMap.patient_id, PatientTagMap.tag_id)
        .filter(
            PatientTagMap.patient_id.in_(req.patient_ids),
            PatientTagMap.tag_id.in_(req.tag_ids),
        )
        .all()
    )
    existing_set = {(row.patient_id, row.tag_id) for row in existing}

    created = 0
    for pid in req.patient_ids:
        for tid in req.tag_ids:
            if (pid, tid) not in existing_set:
                db.add(PatientTagMap(
                    patient_id=pid,
                    tag_id=tid,
                    tagged_by=current_user.id,
                ))
                created += 1

    # 更新每个标签的 patient_count
    if created > 0:
        db.flush()
        for tid in req.tag_ids:
            count = db.query(PatientTagMap).filter(PatientTagMap.tag_id == tid).count()
            db.query(PatientTag).filter(PatientTag.id == tid).update({"patient_count": count})
        db.commit()

    logger.info(
        "批量绑定: %d 条新绑定, 跳过 %d 条已有, by user=%s",
        created, len(existing_set), current_user.id,
    )
    return {"message": "绑定成功", "created": created, "skipped": len(existing_set)}


@router.delete("/unbind")
def batch_unbind_tags(
    req: BatchUnbindRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """批量移除患者标签"""
    if not req.patient_ids or not req.tag_ids:
        raise HTTPException(status_code=400, detail="patient_ids 和 tag_ids 不能为空")

    removed = (
        db.query(PatientTagMap)
        .filter(
            PatientTagMap.patient_id.in_(req.patient_ids),
            PatientTagMap.tag_id.in_(req.tag_ids),
        )
        .delete(synchronize_session="fetch")
    )

    # 更新每个标签的 patient_count
    if removed > 0:
        for tid in req.tag_ids:
            count = db.query(PatientTagMap).filter(PatientTagMap.tag_id == tid).count()
            db.query(PatientTag).filter(PatientTag.id == tid).update({"patient_count": count})
        db.commit()

    logger.info("批量解绑: 移除 %d 条, by user=%s", removed, current_user.id)
    return {"message": "解绑成功", "removed": removed}


# ━━━━━━━━━━━━ 按标签筛选患者 ━━━━━━━━━━━━

@router.get("/patients")
def filter_patients_by_tags(
    tag_ids: str = Query(..., description="逗号分隔的标签ID, 如 1,2,3"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """按标签筛选患者（AND 逻辑：必须同时拥有所有指定标签）"""
    try:
        tid_list = [int(x.strip()) for x in tag_ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(status_code=400, detail="tag_ids 格式错误，应为逗号分隔的整数")
    if not tid_list:
        raise HTTPException(status_code=400, detail="tag_ids 不能为空")

    tag_count = len(tid_list)

    # AND 逻辑：patient_id 必须在每个 tag 下都有记录
    subq = (
        db.query(PatientTagMap.patient_id)
        .filter(PatientTagMap.tag_id.in_(tid_list))
        .group_by(PatientTagMap.patient_id)
        .having(sqlfunc.count(sqlfunc.distinct(PatientTagMap.tag_id)) == tag_count)
        .subquery()
    )

    total = db.query(sqlfunc.count()).select_from(subq).scalar()

    patient_ids = (
        db.query(subq.c.patient_id)
        .order_by(subq.c.patient_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "data": [row.patient_id for row in patient_ids],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
