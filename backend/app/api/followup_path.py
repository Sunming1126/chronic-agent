"""随访路径 API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Any

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.followup_path import FollowUpPath, FollowUpPathNode

router = APIRouter(prefix="/api/followup-paths", tags=["随访路径"])


class NodeSchema(BaseModel):
    id: Optional[str] = None
    type: str
    label: Optional[str] = None
    x: Optional[float] = 0
    y: Optional[float] = 0
    next: Optional[List[Any]] = None
    props: Optional[dict] = None


class PathCreateUpdate(BaseModel):
    name: str
    disease_type: Optional[str] = None
    enabled: Optional[bool] = False
    nodes: Optional[List[NodeSchema]] = []


@router.get("")
def list_paths(
    disease_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取随访路径列表"""
    q = db.query(FollowUpPath)
    if disease_type:
        q = q.filter(FollowUpPath.disease_type == disease_type)
    q = q.order_by(FollowUpPath.updated_at.desc())
    paths = q.all()
    return {"data": [
        {
            "id": p.id,
            "name": p.name,
            "disease_type": p.disease_type,
            "status": p.status,
            "is_default": p.is_default,
            "node_count": len(p.nodes) if p.nodes else 0,
            "created_at": str(p.created_at) if p.created_at else None,
            "updated_at": str(p.updated_at) if p.updated_at else None,
        }
        for p in paths
    ]}


@router.get("/{path_id}")
def get_path(
    path_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取随访路径详情"""
    path = db.query(FollowUpPath).filter(FollowUpPath.id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="路径不存在")
    return {
        "data": {
            "id": path.id,
            "name": path.name,
            "disease_type": path.disease_type,
            "status": path.status,
            "is_default": path.is_default,
            "enabled": path.status == "active",
            "nodes": [
                {
                    "id": n.id,
                    "type": n.node_type,
                    "label": n.label,
                    "x": n.position_x,
                    "y": n.position_y,
                    "next": n.next_nodes or [],
                    "props": n.config or {},
                }
                for n in (path.nodes or [])
            ],
        }
    }


@router.post("")
def create_path(
    body: PathCreateUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建随访路径"""
    path = FollowUpPath(
        name=body.name,
        disease_type=body.disease_type,
        status="active" if body.enabled else "draft",
        created_by=current_user.id,
    )
    db.add(path)
    db.flush()

    for node_data in (body.nodes or []):
        node = FollowUpPathNode(
            path_id=path.id,
            node_type=node_data.type,
            label=node_data.label,
            position_x=node_data.x or 0,
            position_y=node_data.y or 0,
            next_nodes=node_data.next,
            config=node_data.props,
        )
        db.add(node)

    db.commit()
    db.refresh(path)
    return {"data": {"id": path.id}, "message": "路径保存成功"}


@router.put("/{path_id}")
def update_path(
    path_id: int,
    body: PathCreateUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新随访路径"""
    path = db.query(FollowUpPath).filter(FollowUpPath.id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="路径不存在")

    path.name = body.name
    path.disease_type = body.disease_type
    path.status = "active" if body.enabled else "draft"

    # 删除旧节点，重建
    db.query(FollowUpPathNode).filter(FollowUpPathNode.path_id == path_id).delete()

    for node_data in (body.nodes or []):
        node = FollowUpPathNode(
            path_id=path.id,
            node_type=node_data.type,
            label=node_data.label,
            position_x=node_data.x or 0,
            position_y=node_data.y or 0,
            next_nodes=node_data.next,
            config=node_data.props,
        )
        db.add(node)

    db.commit()
    return {"message": "路径更新成功"}


@router.delete("/{path_id}")
def delete_path(
    path_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除随访路径"""
    path = db.query(FollowUpPath).filter(FollowUpPath.id == path_id).first()
    if not path:
        raise HTTPException(status_code=404, detail="路径不存在")
    db.delete(path)
    db.commit()
    return {"message": "路径已删除"}
