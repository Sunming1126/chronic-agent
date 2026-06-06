"""共享 Pydantic schemas"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any, Generic, TypeVar
from datetime import datetime
from enum import Enum

T = TypeVar("T")


class PaginationParams(BaseModel):
    """分页参数"""
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应"""
    items: List[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0


class CommonResponse(BaseModel):
    """通用响应"""
    success: bool = True
    message: str = "操作成功"
    data: Any = None


class IdResponse(BaseModel):
    """返回ID的响应"""
    id: int
    message: str = "操作成功"


class BatchOperationResult(BaseModel):
    """批量操作结果"""
    success_count: int = 0
    fail_count: int = 0
    errors: List[str] = Field(default_factory=list)


class DateRangeParams(BaseModel):
    """日期范围参数"""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class StatusEnum(str, Enum):
    """通用状态枚举"""
    draft = "draft"
    active = "active"
    inactive = "inactive"
    archived = "archived"
