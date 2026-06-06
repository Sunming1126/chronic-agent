"""系统用户管理接口"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..database.base import get_db
from ..models.auth import SysUser, SysRole
from ..core.security import hash_password
from ..core.deps import require_role

router = APIRouter(prefix="/api/sys-user", tags=["系统用户管理"])


class SysUserCreate(BaseModel):
    username: str
    password: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    role_ids: List[int] = []


class SysUserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    status: Optional[int] = None
    password: Optional[str] = None
    role_ids: Optional[List[int]] = None


class SysUserOut(BaseModel):
    id: int
    username: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    status: int
    roles: List[dict]

    class Config:
        from_attributes = True


@router.get("", response_model=List[SysUserOut])
def list_users(
    keyword: str = Query("", description="搜索关键字"),
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    q = db.query(SysUser)
    if keyword:
        q = q.filter(SysUser.name.ilike(f"%{keyword}%") | SysUser.username.ilike(f"%{keyword}%"))
    users = q.order_by(SysUser.id).all()
    return [
        SysUserOut(
            id=u.id, username=u.username, name=u.name,
            phone=u.phone, email=u.email, status=u.status,
            roles=[{"id": r.id, "code": r.code, "name": r.name} for r in u.roles],
        )
        for u in users
    ]


@router.post("", response_model=SysUserOut)
def create_user(req: SysUserCreate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    if db.query(SysUser).filter(SysUser.username == req.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = SysUser(
        username=req.username,
        password_hash=hash_password(req.password),
        name=req.name,
        phone=req.phone,
        email=req.email,
    )
    if req.role_ids:
        roles = db.query(SysRole).filter(SysRole.id.in_(req.role_ids)).all()
        user.roles = roles
    db.add(user)
    db.commit()
    db.refresh(user)
    return SysUserOut(
        id=user.id, username=user.username, name=user.name,
        phone=user.phone, email=user.email, status=user.status,
        roles=[{"id": r.id, "code": r.code, "name": r.name} for r in user.roles],
    )


@router.put("/{user_id}", response_model=SysUserOut)
def update_user(user_id: int, req: SysUserUpdate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    user = db.query(SysUser).filter(SysUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    if req.name is not None:
        user.name = req.name
    if req.phone is not None:
        user.phone = req.phone
    if req.email is not None:
        user.email = req.email
    if req.status is not None:
        user.status = req.status
    if req.password:
        user.password_hash = hash_password(req.password)
    if req.role_ids is not None:
        roles = db.query(SysRole).filter(SysRole.id.in_(req.role_ids)).all()
        user.roles = roles
    db.commit()
    db.refresh(user)
    return SysUserOut(
        id=user.id, username=user.username, name=user.name,
        phone=user.phone, email=user.email, status=user.status,
        roles=[{"id": r.id, "code": r.code, "name": r.name} for r in user.roles],
    )


@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    user = db.query(SysUser).filter(SysUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    db.delete(user)
    db.commit()
    return {"message": "删除成功"}
