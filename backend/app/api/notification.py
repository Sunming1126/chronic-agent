"""通知 REST API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional

from ..database import get_db
from ..models.notification import Notification

router = APIRouter(prefix="/api/notification", tags=["notification"])


@router.get("/{user_id}")
def get_notifications(
    user_id: int,
    category: Optional[str] = None,
    is_read: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """获取通知列表（分页、分类、已读筛选）"""
    query = db.query(Notification).filter(Notification.user_id == user_id)

    if category:
        query = query.filter(Notification.category == category)
    if is_read is not None:
        query = query.filter(Notification.is_read == is_read)

    query = query.filter(Notification.is_dismissed == False)

    total = query.count()
    items = query.order_by(Notification.created_at.desc()) \
        .offset((page - 1) * page_size) \
        .limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "data": [n.to_dict() for n in items],
    }


@router.get("/{user_id}/unread-count")
def get_unread_count(user_id: int, db: Session = Depends(get_db)):
    """获取未读通知数"""
    count = db.query(Notification).filter(
        and_(
            Notification.user_id == user_id,
            Notification.is_read == False,
            Notification.is_dismissed == False,
        )
    ).count()
    return {"unread_count": count}


@router.put("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db)):
    """标记单条通知已读"""
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    notification.is_read = True
    db.commit()
    return {"message": "已标记为已读"}


@router.put("/batch-read/{user_id}")
def batch_read(user_id: int, db: Session = Depends(get_db)):
    """全部标记已读"""
    db.query(Notification).filter(
        and_(
            Notification.user_id == user_id,
            Notification.is_read == False,
        )
    ).update({"is_read": True})
    db.commit()
    return {"message": "全部已读"}


@router.put("/{notification_id}/dismiss")
def dismiss_notification(notification_id: int, db: Session = Depends(get_db)):
    """隐藏/删除通知"""
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    notification.is_dismissed = True
    db.commit()
    return {"message": "已隐藏"}
