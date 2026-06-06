"""系统角色管理接口"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..database.base import get_db
from ..models.auth import SysRole, SysMenu
from ..core.deps import require_role

router = APIRouter(prefix="/api/sys-role", tags=["角色管理"])


class RoleCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    menu_ids: List[int] = []


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[int] = None
    menu_ids: Optional[List[int]] = None


class RoleOut(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str] = None
    status: int
    menu_ids: List[int]

    class Config:
        from_attributes = True


@router.get("", response_model=List[RoleOut])
def list_roles(db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    roles = db.query(SysRole).order_by(SysRole.id).all()
    return [
        RoleOut(
            id=r.id, code=r.code, name=r.name,
            description=r.description, status=r.status,
            menu_ids=[m.id for m in r.menus],
        )
        for r in roles
    ]


@router.post("", response_model=RoleOut)
def create_role(req: RoleCreate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    if db.query(SysRole).filter(SysRole.code == req.code).first():
        raise HTTPException(status_code=400, detail="角色编码已存在")
    role = SysRole(code=req.code, name=req.name, description=req.description)
    if req.menu_ids:
        role.menus = db.query(SysMenu).filter(SysMenu.id.in_(req.menu_ids)).all()
    db.add(role)
    db.commit()
    db.refresh(role)
    return RoleOut(
        id=role.id, code=role.code, name=role.name,
        description=role.description, status=role.status,
        menu_ids=[m.id for m in role.menus],
    )


@router.put("/{role_id}", response_model=RoleOut)
def update_role(role_id: int, req: RoleUpdate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    role = db.query(SysRole).filter(SysRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    if req.name is not None:
        role.name = req.name
    if req.description is not None:
        role.description = req.description
    if req.status is not None:
        role.status = req.status
    if req.menu_ids is not None:
        role.menus = db.query(SysMenu).filter(SysMenu.id.in_(req.menu_ids)).all()
    db.commit()
    db.refresh(role)
    return RoleOut(
        id=role.id, code=role.code, name=role.name,
        description=role.description, status=role.status,
        menu_ids=[m.id for m in role.menus],
    )


@router.delete("/{role_id}")
def delete_role(role_id: int, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    role = db.query(SysRole).filter(SysRole.id == role_id).first()
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    db.delete(role)
    db.commit()
    return {"message": "删除成功"}
