"""智能预警API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.alert import Alert, AlertRule

router = APIRouter(prefix="/api/alert", tags=["智能预警"])


# --- Pydantic 模型 ---

class AlertHandleRequest(BaseModel):
    handled_by: str
    handled_note: Optional[str] = None

class AlertRuleCreate(BaseModel):
    user_id: Optional[int] = None
    metric_type: str
    condition: str
    threshold_value: float
    severity: str = "warning"


# --- 辅助函数 ---

def _alert_to_dict(a: Alert) -> dict:
    return {
        "id": a.id,
        "user_id": a.user_id,
        "alert_type": a.alert_type,
        "severity": a.severity,
        "title": a.title,
        "message": a.message,
        "trigger_value": a.trigger_value,
        "threshold": a.threshold,
        "source_data_id": a.source_data_id,
        "is_read": a.is_read,
        "is_handled": a.is_handled,
        "handled_by": a.handled_by,
        "handled_note": a.handled_note,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
    }

def _rule_to_dict(r: AlertRule) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "metric_type": r.metric_type,
        "condition": r.condition,
        "threshold_value": r.threshold_value,
        "severity": r.severity,
        "is_active": r.is_active,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }


# --- API 路由 ---

@router.get("/{user_id}")
def get_alerts(user_id: int, severity: Optional[str] = None, is_read: Optional[bool] = None, limit: int = 50, db: Session = Depends(get_db)):
    """获取用户预警列表"""
    query = db.query(Alert).filter(Alert.user_id == user_id)
    if severity:
        query = query.filter(Alert.severity == severity)
    if is_read is not None:
        query = query.filter(Alert.is_read == is_read)
    alerts = query.order_by(desc(Alert.created_at)).limit(limit).all()
    return {"data": [_alert_to_dict(a) for a in alerts]}


@router.get("/unread-count/{user_id}")
def get_unread_count(user_id: int, db: Session = Depends(get_db)):
    """获取未读预警数量"""
    count = db.query(Alert).filter(
        and_(Alert.user_id == user_id, Alert.is_read == False)
    ).count()
    return {"data": {"unread_count": count}}


@router.put("/{alert_id}/read")
def mark_as_read(alert_id: int, db: Session = Depends(get_db)):
    """标记预警已读"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="预警记录不存在")
    alert.is_read = True
    db.commit()
    return {"success": True, "message": "已标记为已读"}


@router.put("/{alert_id}/handle")
def handle_alert(alert_id: int, data: AlertHandleRequest, db: Session = Depends(get_db)):
    """处理预警"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="预警记录不存在")
    alert.is_handled = True
    alert.is_read = True
    alert.handled_by = data.handled_by
    alert.handled_note = data.handled_note
    db.commit()
    return {"success": True, "data": _alert_to_dict(alert)}


@router.put("/batch-read/{user_id}")
def batch_mark_read(user_id: int, db: Session = Depends(get_db)):
    """批量标记所有未读预警为已读"""
    updated = db.query(Alert).filter(
        and_(Alert.user_id == user_id, Alert.is_read == False)
    ).update({"is_read": True})
    db.commit()
    return {"success": True, "data": {"updated_count": updated}}


@router.get("/rules/{user_id}")
def get_alert_rules(user_id: int, db: Session = Depends(get_db)):
    """获取预警规则（用户自定义 + 全局规则）"""
    rules = db.query(AlertRule).filter(
        and_(AlertRule.is_active == True,
             (AlertRule.user_id == user_id) | (AlertRule.user_id == None))
    ).all()
    return {"data": [_rule_to_dict(r) for r in rules]}


@router.post("/rules")
def create_alert_rule(data: AlertRuleCreate, db: Session = Depends(get_db)):
    """创建自定义预警规则"""
    rule = AlertRule(
        user_id=data.user_id,
        metric_type=data.metric_type,
        condition=data.condition,
        threshold_value=data.threshold_value,
        severity=data.severity,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"success": True, "data": _rule_to_dict(rule)}
