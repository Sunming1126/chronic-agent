"""FastAPI依赖注入 - 认证相关"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..database.base import get_db
from ..models.auth import SysUser
from .security import decode_access_token

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> SysUser:
    """从JWT token获取当前登录用户"""
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token无效或已过期")
    user_id = int(payload.get("sub")) if payload.get("sub") else None
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token无效")
    user = db.query(SysUser).filter(SysUser.id == user_id, SysUser.status == 1).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在或已禁用")
    return user


def require_role(*role_codes: str):
    """角色校验依赖工厂"""
    def _check(current_user: SysUser = Depends(get_current_user)):
        user_roles = {r.code for r in current_user.roles}
        if "admin" in user_roles:
            return current_user
        if not user_roles.intersection(role_codes):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权访问")
        return current_user
    return _check
