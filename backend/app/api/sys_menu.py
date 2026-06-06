"""系统菜单管理接口"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional

from ..database.base import get_db
from ..models.auth import SysMenu
from ..core.deps import require_role

router = APIRouter(prefix="/api/sys-menu", tags=["菜单管理"])


class MenuCreate(BaseModel):
    parent_id: int = 0
    name: str
    path: Optional[str] = None
    component: Optional[str] = None
    icon: Optional[str] = None
    menu_type: int = 1
    sort_order: int = 0
    visible: bool = True


class MenuUpdate(BaseModel):
    parent_id: Optional[int] = None
    name: Optional[str] = None
    path: Optional[str] = None
    component: Optional[str] = None
    icon: Optional[str] = None
    menu_type: Optional[int] = None
    sort_order: Optional[int] = None
    visible: Optional[bool] = None
    status: Optional[int] = None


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
    status: int
    children: List["MenuOut"] = []

    class Config:
        from_attributes = True


@router.get("/tree", response_model=List[MenuOut])
def get_menu_tree(db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    menus = db.query(SysMenu).filter(SysMenu.status == 1).order_by(SysMenu.sort_order).all()
    return _build_tree(menus, 0)


@router.get("", response_model=List[MenuOut])
def list_menus(db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    """返回平铺列表（供菜单管理页面使用）"""
    menus = db.query(SysMenu).order_by(SysMenu.sort_order).all()
    return _build_tree(menus, 0)


@router.post("", response_model=MenuOut)
def create_menu(req: MenuCreate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    menu = SysMenu(**req.model_dump())
    db.add(menu)
    db.commit()
    db.refresh(menu)
    return MenuOut(
        id=menu.id, parent_id=menu.parent_id, name=menu.name,
        path=menu.path, component=menu.component, icon=menu.icon,
        menu_type=menu.menu_type, sort_order=menu.sort_order,
        visible=menu.visible, status=menu.status,
    )


@router.put("/{menu_id}", response_model=MenuOut)
def update_menu(menu_id: int, req: MenuUpdate, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    menu = db.query(SysMenu).filter(SysMenu.id == menu_id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="菜单不存在")
    for k, v in req.model_dump(exclude_unset=True).items():
        if k == "parent_id" and v is None:
            v = 0
        setattr(menu, k, v)
    db.commit()
    db.refresh(menu)
    return MenuOut(
        id=menu.id, parent_id=menu.parent_id, name=menu.name,
        path=menu.path, component=menu.component, icon=menu.icon,
        menu_type=menu.menu_type, sort_order=menu.sort_order,
        visible=menu.visible, status=menu.status,
    )


@router.delete("/{menu_id}")
def delete_menu(menu_id: int, db: Session = Depends(get_db), _=Depends(require_role("admin"))):
    menu = db.query(SysMenu).filter(SysMenu.id == menu_id).first()
    if not menu:
        raise HTTPException(status_code=404, detail="菜单不存在")
    # 删除子菜单
    db.query(SysMenu).filter(SysMenu.parent_id == menu_id).delete()
    db.delete(menu)
    db.commit()
    return {"message": "删除成功"}


def _build_tree(menus, parent_id):
    tree = []
    for m in menus:
        if m.parent_id == parent_id:
            node = MenuOut(
                id=m.id, parent_id=m.parent_id, name=m.name,
                path=m.path, component=m.component, icon=m.icon,
                menu_type=m.menu_type, sort_order=m.sort_order,
                visible=m.visible, status=m.status,
                children=_build_tree(menus, m.id),
            )
            tree.append(node)
    return tree
