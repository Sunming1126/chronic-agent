"""随访任务配置 API — TaskConfig.vue"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc
from pydantic import BaseModel
from typing import Optional
from datetime import date

from ..database.base import get_db
from ..models.followup_task import FollowUpTaskConfig, FollowUpTaskItem

router = APIRouter(prefix="/api/followup-task", tags=["随访任务配置"])


class TaskConfigCreate(BaseModel):
    name: str
    disease_type: str
    follow_type: str
    frequency: str = "每月"
    assignee_id: Optional[int] = None
    assignee_name: Optional[str] = None
    patient_count: int = 0


class TaskConfigUpdate(BaseModel):
    name: Optional[str] = None
    disease_type: Optional[str] = None
    follow_type: Optional[str] = None
    frequency: Optional[str] = None
    assignee_id: Optional[int] = None
    assignee_name: Optional[str] = None
    patient_count: Optional[int] = None
    status: Optional[str] = None


@router.get("/stats")
def task_stats(db: Session = Depends(get_db)):
    """任务配置统计概览"""
    active = db.query(FollowUpTaskConfig).filter(FollowUpTaskConfig.status == "active").count()
    total_configs = db.query(FollowUpTaskConfig).count()

    today = date.today()
    due_today = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date == today,
        FollowUpTaskItem.status == "待处理",
    ).count()
    overdue = db.query(FollowUpTaskItem).filter(
        FollowUpTaskItem.scheduled_date < today,
        FollowUpTaskItem.status == "待处理",
    ).count()

    total_items = db.query(FollowUpTaskItem).count()
    completed_items = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.status == "已完成").count()
    rate = round(completed_items / total_items * 100, 1) if total_items > 0 else 0

    return {
        "activeTasks": active,
        "dueToday": due_today,
        "overdueTasks": overdue,
        "completionRate": rate,
    }


@router.get("/list")
def task_list(
    keyword: Optional[str] = Query(None),
    disease_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """任务配置列表"""
    q = db.query(FollowUpTaskConfig)
    if keyword:
        q = q.filter(FollowUpTaskConfig.name.ilike(f"%{keyword}%"))
    if disease_type:
        q = q.filter(FollowUpTaskConfig.disease_type == disease_type)
    if status:
        q = q.filter(FollowUpTaskConfig.status == status)

    total = q.count()
    rows = q.order_by(FollowUpTaskConfig.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in rows:
        items.append({
            "id": r.id,
            "name": r.name,
            "diseaseType": r.disease_type,
            "followType": r.follow_type,
            "frequency": r.frequency,
            "assignee": r.assignee_name or "",
            "patientCount": r.patient_count,
            "status": r.status,
            "createdAt": r.created_at.strftime("%Y-%m-%d") if r.created_at else None,
        })
    return {"data": items, "total": total, "page": page, "page_size": page_size}


@router.post("")
def create_task_config(req: TaskConfigCreate, db: Session = Depends(get_db)):
    """创建任务配置"""
    cfg = FollowUpTaskConfig(
        name=req.name,
        disease_type=req.disease_type,
        follow_type=req.follow_type,
        frequency=req.frequency,
        assignee_id=req.assignee_id,
        assignee_name=req.assignee_name,
        patient_count=req.patient_count,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return {"id": cfg.id, "message": "创建成功"}


@router.put("/{config_id}")
def update_task_config(config_id: int, req: TaskConfigUpdate, db: Session = Depends(get_db)):
    """更新任务配置"""
    cfg = db.query(FollowUpTaskConfig).filter(FollowUpTaskConfig.id == config_id).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="任务配置不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(cfg, field, value)
    db.commit()
    return {"message": "更新成功"}


@router.put("/{config_id}/toggle")
def toggle_task_config(config_id: int, db: Session = Depends(get_db)):
    """暂停/恢复任务"""
    cfg = db.query(FollowUpTaskConfig).filter(FollowUpTaskConfig.id == config_id).first()
    if not cfg:
        raise HTTPException(status_code=404, detail="任务配置不存在")
    cfg.status = "paused" if cfg.status == "active" else "active"
    db.commit()
    return {"message": "状态已切换", "status": cfg.status}
