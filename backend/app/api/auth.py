"""认证接口 - 登录 / 获取当前用户信息"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..database.base import get_db
from ..models.auth import SysUser, SysMenu, sys_role_menu
from ..core.security import verify_password, create_access_token
from ..core.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["认证"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str
    name: str


class MenuOut(BaseModel):
    id: int
    parent_id: int
    name: str
    path: Optional[str] = None
    component: Optional[str] = None
    icon: Optional[str] = None
    menu_type: int
    sort_order: int
    visible: bool
    children: List["MenuOut"] = []

    class Config:
        from_attributes = True


class UserInfoOut(BaseModel):
    id: int
    username: str
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    avatar: Optional[str] = None
    roles: List[str]
    menus: List[MenuOut]


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(SysUser).filter(SysUser.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if user.status != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被禁用")
    token = create_access_token({"sub": str(user.id)})
    return LoginResponse(token=token, username=user.username, name=user.name)


@router.get("/info", response_model=UserInfoOut)
def get_user_info(current_user: SysUser = Depends(get_current_user), db: Session = Depends(get_db)):
    role_codes = [r.code for r in current_user.roles]
    role_ids = [r.id for r in current_user.roles]

    # 查询该用户所有角色拥有的菜单
    if "admin" in role_codes:
        menus = db.query(SysMenu).filter(SysMenu.status == 1).order_by(SysMenu.sort_order).all()
    else:
        menus = (
            db.query(SysMenu)
            .join(sys_role_menu, SysMenu.id == sys_role_menu.c.menu_id)
            .filter(sys_role_menu.c.role_id.in_(role_ids), SysMenu.status == 1)
            .order_by(SysMenu.sort_order)
            .all()
        )
        # 去重
        seen = set()
        unique = []
        for m in menus:
            if m.id not in seen:
                seen.add(m.id)
                unique.append(m)
        menus = unique

    # 构建菜单树
    menu_tree = _build_tree(menus, 0)

    return UserInfoOut(
        id=current_user.id,
        username=current_user.username,
        name=current_user.name,
        phone=current_user.phone,
        email=current_user.email,
        avatar=current_user.avatar,
        roles=role_codes,
        menus=menu_tree,
    )


def _build_tree(menus, parent_id):
    tree = []
    for m in menus:
        if m.parent_id == parent_id:
            node = MenuOut(
                id=m.id,
                parent_id=m.parent_id,
                name=m.name,
                path=m.path,
                component=m.component,
                icon=m.icon,
                menu_type=m.menu_type,
                sort_order=m.sort_order,
                visible=m.visible,
                children=_build_tree(menus, m.id),
            )
            tree.append(node)
    return tree
