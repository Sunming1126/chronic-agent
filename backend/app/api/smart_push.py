"""智能推送API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from ..database.base import get_db
from ..models.smart_push import PushRecord, PushTemplate, PushRule

router = APIRouter(prefix="/api/smart-push", tags=["智能推送"])


# ---- Pydantic ----

class TemplateCreate(BaseModel):
    name: str
    type: str
    content: str

class RuleCreate(BaseModel):
    name: str
    trigger_condition: str
    template_name: Optional[str] = None
    channel: str = "APP"
    enabled: bool = True

class PushCreate(BaseModel):
    receiver: str
    receiver_id: Optional[int] = None
    content: str
    channel: str = "APP"
    template_id: Optional[int] = None


# ---- 统计 ----

@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    """推送统计概览"""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = db.query(sa_func.count(PushRecord.id)).filter(PushRecord.push_time >= today).scalar() or 0
    success_count = db.query(sa_func.count(PushRecord.id)).filter(
        PushRecord.push_time >= today, PushRecord.status == "成功"
    ).scalar() or 0
    pending_count = db.query(sa_func.count(PushRecord.id)).filter(PushRecord.status == "待发送").scalar() or 0
    rule_count = db.query(sa_func.count(PushRule.id)).filter(PushRule.enabled == True).scalar() or 0
    success_rate = round(success_count / today_count * 100, 1) if today_count > 0 else 100.0

    return {
        "data": {
            "todayPush": today_count,
            "successRate": success_rate,
            "pending": pending_count,
            "autoRules": rule_count,
        }
    }


# ---- 推送记录 ----

@router.get("/records")
def list_records(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """推送记录列表"""
    query = db.query(PushRecord)
    if status:
        query = query.filter(PushRecord.status == status)
    total = query.count()
    rows = query.order_by(PushRecord.push_time.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [
            {
                "id": r.id,
                "receiver": r.receiver,
                "content": r.content,
                "channel": r.channel,
                "status": r.status,
                "time": r.push_time.strftime("%Y-%m-%d %H:%M") if r.push_time else None,
            }
            for r in rows
        ],
        "total": total,
    }


@router.post("/records")
def create_record(data: PushCreate, db: Session = Depends(get_db)):
    """创建推送记录"""
    rec = PushRecord(
        receiver=data.receiver,
        receiver_id=data.receiver_id,
        content=data.content,
        channel=data.channel,
        status="成功",
        template_id=data.template_id,
    )
    db.add(rec)
    db.commit()
    return {"success": True, "data": {"id": rec.id}}


@router.put("/records/{record_id}/retry")
def retry_record(record_id: int, db: Session = Depends(get_db)):
    """重试推送"""
    rec = db.query(PushRecord).filter(PushRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    rec.status = "成功"
    rec.push_time = datetime.now()
    db.commit()
    return {"success": True}


# ---- 推送模板 ----

@router.get("/templates")
def list_templates(db: Session = Depends(get_db)):
    """模板列表"""
    rows = db.query(PushTemplate).order_by(PushTemplate.used_count.desc()).all()
    return {
        "data": [
            {
                "id": t.id,
                "name": t.name,
                "type": t.type,
                "content": t.content,
                "usedCount": t.used_count,
            }
            for t in rows
        ]
    }


@router.post("/templates")
def create_template(data: TemplateCreate, db: Session = Depends(get_db)):
    """创建模板"""
    tpl = PushTemplate(name=data.name, type=data.type, content=data.content)
    db.add(tpl)
    db.commit()
    return {"success": True, "data": {"id": tpl.id}}


@router.delete("/templates/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    """删除模板"""
    tpl = db.query(PushTemplate).filter(PushTemplate.id == template_id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="模板不存在")
    db.delete(tpl)
    db.commit()
    return {"success": True}


# ---- 推送规则 ----

@router.get("/rules")
def list_rules(db: Session = Depends(get_db)):
    """规则列表"""
    rows = db.query(PushRule).order_by(PushRule.id).all()
    return {
        "data": [
            {
                "id": r.id,
                "name": r.name,
                "trigger": r.trigger_condition,
                "template": r.template_name,
                "channel": r.channel,
                "enabled": r.enabled,
                "triggerCount": r.trigger_count,
            }
            for r in rows
        ]
    }


@router.post("/rules")
def create_rule(data: RuleCreate, db: Session = Depends(get_db)):
    """创建规则"""
    rule = PushRule(
        name=data.name,
        trigger_condition=data.trigger_condition,
        template_name=data.template_name,
        channel=data.channel,
        enabled=data.enabled,
    )
    db.add(rule)
    db.commit()
    return {"success": True, "data": {"id": rule.id}}


@router.put("/rules/{rule_id}/toggle")
def toggle_rule(rule_id: int, db: Session = Depends(get_db)):
    """切换规则启用状态"""
    rule = db.query(PushRule).filter(PushRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    rule.enabled = not rule.enabled
    db.commit()
    return {"success": True, "enabled": rule.enabled}


@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    """删除规则"""
    rule = db.query(PushRule).filter(PushRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="规则不存在")
    db.delete(rule)
    db.commit()
    return {"success": True}
