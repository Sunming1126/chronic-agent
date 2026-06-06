"""批量消息API"""

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional, List

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.batch_message import MessageTemplate, BatchMessageJob, BatchMessageRecord
from ..models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/batch-message", tags=["批量消息"])


# ---- Pydantic 模型 ----

class TemplateCreate(BaseModel):
    name: str
    channel: str
    type: Optional[str] = None
    content: str
    variables: Optional[list] = None
    sms_template_id: Optional[str] = None


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    channel: Optional[str] = None
    type: Optional[str] = None
    content: Optional[str] = None
    variables: Optional[list] = None
    sms_template_id: Optional[str] = None
    is_active: Optional[bool] = None


class JobCreate(BaseModel):
    name: str
    template_id: Optional[int] = None
    channel: str
    target_filter: Optional[dict] = None
    schedule_type: str = "immediate"
    scheduled_at: Optional[datetime] = None


class JobSendRequest(BaseModel):
    """可选: 发送时附加参数"""
    pass


# ---- 辅助函数 ----

def _template_to_dict(t: MessageTemplate) -> dict:
    return {
        "id": t.id,
        "name": t.name,
        "channel": t.channel,
        "type": t.type,
        "content": t.content,
        "variables": t.variables,
        "sms_template_id": t.sms_template_id,
        "is_active": t.is_active,
        "created_by": t.created_by,
        "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S") if t.created_at else None,
        "updated_at": t.updated_at.strftime("%Y-%m-%d %H:%M:%S") if t.updated_at else None,
    }


def _job_to_dict(j: BatchMessageJob, include_records: bool = False) -> dict:
    d = {
        "id": j.id,
        "name": j.name,
        "template_id": j.template_id,
        "channel": j.channel,
        "target_filter": j.target_filter,
        "total_count": j.total_count,
        "sent_count": j.sent_count,
        "failed_count": j.failed_count,
        "schedule_type": j.schedule_type,
        "scheduled_at": j.scheduled_at.strftime("%Y-%m-%d %H:%M:%S") if j.scheduled_at else None,
        "status": j.status,
        "created_by": j.created_by,
        "created_at": j.created_at.strftime("%Y-%m-%d %H:%M:%S") if j.created_at else None,
        "updated_at": j.updated_at.strftime("%Y-%m-%d %H:%M:%S") if j.updated_at else None,
    }
    if j.template:
        d["template_name"] = j.template.name
    if include_records:
        d["record_stats"] = {
            "total": j.total_count,
            "sent": j.sent_count,
            "failed": j.failed_count,
            "pending": j.total_count - j.sent_count - j.failed_count,
        }
    return d


def _record_to_dict(r: BatchMessageRecord) -> dict:
    return {
        "id": r.id,
        "job_id": r.job_id,
        "patient_id": r.patient_id,
        "phone": r.phone,
        "content": r.content,
        "channel": r.channel,
        "status": r.status,
        "error_message": r.error_message,
        "sent_at": r.sent_at.strftime("%Y-%m-%d %H:%M:%S") if r.sent_at else None,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }


def _query_target_patients(db: Session, target_filter: Optional[dict]) -> list:
    """根据筛选条件查询目标患者列表"""
    query = db.query(User)
    if target_filter:
        if "disease_type" in target_filter:
            query = query.filter(User.disease_type == target_filter["disease_type"])
        if "gender" in target_filter:
            query = query.filter(User.gender == target_filter["gender"])
        if "min_age" in target_filter:
            query = query.filter(User.age >= target_filter["min_age"])
        if "max_age" in target_filter:
            query = query.filter(User.age <= target_filter["max_age"])
    return query.all()


# ---- 模板接口 ----

@router.get("/templates")
def list_templates(
    channel: Optional[str] = Query(None, description="渠道: sms/wechat/app/voice"),
    type: Optional[str] = Query(None, description="类型: followup_reminder/health_education/medication_reminder/custom"),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """模板列表"""
    query = db.query(MessageTemplate)
    if channel:
        query = query.filter(MessageTemplate.channel == channel)
    if type:
        query = query.filter(MessageTemplate.type == type)
    rows = query.order_by(MessageTemplate.created_at.desc()).all()
    return {"data": [_template_to_dict(t) for t in rows]}


@router.post("/templates")
def create_template(
    data: TemplateCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建消息模板"""
    tpl = MessageTemplate(
        name=data.name,
        channel=data.channel,
        type=data.type,
        content=data.content,
        variables=data.variables,
        sms_template_id=data.sms_template_id,
        is_active=True,
        created_by=current_user.id,
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    logger.info("用户 %s 创建消息模板: %s", current_user.id, data.name)
    return {"success": True, "data": _template_to_dict(tpl)}


@router.put("/templates/{id}")
def update_template(
    id: int,
    data: TemplateUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新消息模板"""
    tpl = db.query(MessageTemplate).filter(MessageTemplate.id == id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="模板不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tpl, field, value)
    db.commit()
    db.refresh(tpl)
    return {"success": True, "data": _template_to_dict(tpl)}


@router.delete("/templates/{id}")
def delete_template(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除消息模板"""
    tpl = db.query(MessageTemplate).filter(MessageTemplate.id == id).first()
    if not tpl:
        raise HTTPException(status_code=404, detail="模板不存在")
    # 检查是否有关联任务
    job_count = db.query(BatchMessageJob).filter(BatchMessageJob.template_id == id).count()
    if job_count > 0:
        raise HTTPException(status_code=400, detail=f"该模板已关联 {job_count} 个发送任务，无法删除")
    db.delete(tpl)
    db.commit()
    logger.info("用户 %s 删除消息模板: id=%s", current_user.id, id)
    return {"success": True, "message": "删除成功"}


# ---- 任务接口 ----

@router.get("/jobs")
def list_jobs(
    status: Optional[str] = Query(None, description="状态: pending/sending/completed/cancelled"),
    channel: Optional[str] = Query(None, description="渠道: sms/wechat/app/voice"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """任务列表"""
    query = db.query(BatchMessageJob)
    if status:
        query = query.filter(BatchMessageJob.status == status)
    if channel:
        query = query.filter(BatchMessageJob.channel == channel)
    total = query.count()
    rows = (
        query
        .order_by(BatchMessageJob.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [_job_to_dict(j) for j in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/jobs")
def create_job(
    data: JobCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建群发任务"""
    # 校验模板
    if data.template_id:
        tpl = db.query(MessageTemplate).filter(MessageTemplate.id == data.template_id).first()
        if not tpl:
            raise HTTPException(status_code=404, detail="模板不存在")

    job = BatchMessageJob(
        name=data.name,
        template_id=data.template_id,
        channel=data.channel,
        target_filter=data.target_filter,
        schedule_type=data.schedule_type,
        scheduled_at=data.scheduled_at,
        status="pending",
        created_by=current_user.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    logger.info("用户 %s 创建群发任务: %s", current_user.id, data.name)
    return {"success": True, "data": _job_to_dict(job)}


@router.get("/jobs/{id}")
def get_job_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """任务详情（含发送记录统计）"""
    job = db.query(BatchMessageJob).filter(BatchMessageJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"data": _job_to_dict(job, include_records=True)}


@router.post("/jobs/{id}/send")
def send_job(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """执行发送（mock: 查询目标患者，创建发送记录，模拟发送成功）"""
    job = db.query(BatchMessageJob).filter(BatchMessageJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.status not in ("pending",):
        raise HTTPException(status_code=400, detail=f"任务当前状态为 {job.status}，无法发送")

    job.status = "sending"
    db.flush()

    # 查询目标患者
    patients = _query_target_patients(db, job.target_filter)
    if not patients:
        job.status = "completed"
        job.total_count = 0
        db.commit()
        return {"success": True, "message": "无目标患者", "data": {"total": 0, "sent": 0}}

    # 获取模板内容
    template_content = ""
    if job.template_id:
        tpl = db.query(MessageTemplate).filter(MessageTemplate.id == job.template_id).first()
        if tpl:
            template_content = tpl.content

    # 为每个患者创建发送记录并模拟发送
    sent_count = 0
    for patient in patients:
        record = BatchMessageRecord(
            job_id=job.id,
            patient_id=patient.id,
            phone=patient.phone,
            content=template_content,
            channel=job.channel,
            status="sent",
            sent_at=datetime.now(),
        )
        db.add(record)
        sent_count += 1

    job.total_count = len(patients)
    job.sent_count = sent_count
    job.failed_count = 0
    job.status = "completed"
    db.commit()

    logger.info("群发任务 %s 执行完成: 共 %d 条, 成功 %d 条", job.name, len(patients), sent_count)
    return {
        "success": True,
        "message": "发送完成",
        "data": {
            "total": len(patients),
            "sent": sent_count,
            "failed": 0,
        },
    }


@router.post("/jobs/{id}/cancel")
def cancel_job(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """取消任务"""
    job = db.query(BatchMessageJob).filter(BatchMessageJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    if job.status not in ("pending", "sending"):
        raise HTTPException(status_code=400, detail=f"任务当前状态为 {job.status}，无法取消")
    job.status = "cancelled"
    db.commit()
    logger.info("用户 %s 取消群发任务: id=%s", current_user.id, id)
    return {"success": True, "message": "任务已取消"}


@router.get("/jobs/{id}/records")
def list_job_records(
    id: int,
    status: Optional[str] = Query(None, description="记录状态: pending/sent/failed"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """查看任务的发送记录"""
    job = db.query(BatchMessageJob).filter(BatchMessageJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    query = db.query(BatchMessageRecord).filter(BatchMessageRecord.job_id == id)
    if status:
        query = query.filter(BatchMessageRecord.status == status)
    total = query.count()
    rows = (
        query
        .order_by(BatchMessageRecord.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [_record_to_dict(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/jobs/{id}/retry-failed")
def retry_failed_records(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """重试失败的发送记录"""
    job = db.query(BatchMessageJob).filter(BatchMessageJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")

    failed_records = (
        db.query(BatchMessageRecord)
        .filter(BatchMessageRecord.job_id == id, BatchMessageRecord.status == "failed")
        .all()
    )
    if not failed_records:
        return {"success": True, "message": "没有失败的记录需要重试", "data": {"retried": 0}}

    retried = 0
    for record in failed_records:
        # Mock: 重试后标记为发送成功
        record.status = "sent"
        record.error_message = None
        record.sent_at = datetime.now()
        retried += 1

    # 更新任务统计
    job.sent_count = (job.sent_count or 0) + retried
    job.failed_count = max(0, (job.failed_count or 0) - retried)
    db.commit()

    logger.info("群发任务 %s 重试 %d 条失败记录", job.name, retried)
    return {"success": True, "message": f"重试完成", "data": {"retried": retried}}


# ---- 统计接口 ----

@router.get("/stats")
def batch_message_stats(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """整体统计"""
    total_jobs = db.query(sa_func.count(BatchMessageJob.id)).scalar() or 0
    total_sent = db.query(sa_func.coalesce(sa_func.sum(BatchMessageJob.sent_count), 0)).scalar()
    total_failed = db.query(sa_func.coalesce(sa_func.sum(BatchMessageJob.failed_count), 0)).scalar()

    # 按渠道分组
    channel_rows = (
        db.query(
            BatchMessageJob.channel,
            sa_func.count(BatchMessageJob.id).label("job_count"),
            sa_func.coalesce(sa_func.sum(BatchMessageJob.sent_count), 0).label("sent"),
            sa_func.coalesce(sa_func.sum(BatchMessageJob.failed_count), 0).label("failed"),
        )
        .group_by(BatchMessageJob.channel)
        .all()
    )

    return {
        "data": {
            "total_jobs": total_jobs,
            "total_sent": int(total_sent),
            "total_failed": int(total_failed),
            "by_channel": [
                {
                    "channel": r.channel,
                    "job_count": r.job_count,
                    "sent": int(r.sent),
                    "failed": int(r.failed),
                }
                for r in channel_rows
            ],
        }
    }
