"""系统认证相关模型 - SysUser/SysRole/SysMenu + 关联表"""

from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, SmallInteger,
    ForeignKey, Table, Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

from ..database.base import Base


# ── 角色-菜单 多对多 ──
sys_role_menu = Table(
    "sys_role_menu",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("sys_roles.id", ondelete="CASCADE"), primary_key=True),
    Column("menu_id", Integer, ForeignKey("sys_menus.id", ondelete="CASCADE"), primary_key=True),
)

# ── 用户-角色 多对多 ──
sys_user_role = Table(
    "sys_user_role",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("sys_users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", Integer, ForeignKey("sys_roles.id", ondelete="CASCADE"), primary_key=True),
)


class SysUser(Base):
    """系统用户（医生/管理员等，非患者）"""
    __tablename__ = "sys_users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(100), nullable=False)
    phone = Column(String(20))
    email = Column(String(100))
    avatar = Column(String(255))
    status = Column(SmallInteger, default=1, comment="0=禁用 1=启用")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    roles = relationship("SysRole", secondary=sys_user_role, back_populates="users", lazy="selectin")

    def __repr__(self):
        return f"<SysUser(id={self.id}, username={self.username})>"


class SysRole(Base):
    """系统角色"""
    __tablename__ = "sys_roles"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, comment="角色编码")
    name = Column(String(100), nullable=False, comment="角色名称")
    description = Column(String(255))
    status = Column(SmallInteger, default=1)
    created_at = Column(DateTime, default=func.now())

    users = relationship("SysUser", secondary=sys_user_role, back_populates="roles", lazy="selectin")
    menus = relationship("SysMenu", secondary=sys_role_menu, back_populates="roles", lazy="selectin")

    def __repr__(self):
        return f"<SysRole(id={self.id}, code={self.code})>"


class SysMenu(Base):
    """系统菜单"""
    __tablename__ = "sys_menus"

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, default=0, comment="父菜单ID，0=顶级")
    name = Column(String(100), nullable=False, comment="菜单名称")
    path = Column(String(200), comment="路由路径")
    component = Column(String(255), comment="组件路径")
    icon = Column(String(100), comment="图标")
    menu_type = Column(SmallInteger, default=1, comment="0=目录 1=菜单 2=按钮")
    sort_order = Column(Integer, default=0, comment="排序")
    visible = Column(Boolean, default=True, comment="是否可见")
    status = Column(SmallInteger, default=1, comment="0=禁用 1=启用")
    created_at = Column(DateTime, default=func.now())

    roles = relationship("SysRole", secondary=sys_role_menu, back_populates="menus", lazy="selectin")

    def __repr__(self):
        return f"<SysMenu(id={self.id}, name={self.name})>"
