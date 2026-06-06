"""满意度调查 API"""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.satisfaction_survey import SatisfactionSurvey

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/satisfaction", tags=["满意度调查"])


# ---- Pydantic ----

class SurveyCreate(BaseModel):
    name: str
    questionnaire_id: Optional[int] = None
    target_group: Optional[dict] = None
    channel: str = "app"
    schedule_type: str = "once"
    recurrence_rule: Optional[dict] = None


class SurveyUpdate(BaseModel):
    name: Optional[str] = None
    questionnaire_id: Optional[int] = None
    target_group: Optional[dict] = None
    channel: Optional[str] = None
    schedule_type: Optional[str] = None
    recurrence_rule: Optional[dict] = None


# ---- 调查列表 ----

@router.get("/surveys")
def list_surveys(
    status: Optional[str] = Query(None, description="按状态筛选: draft/active/completed/cancelled"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """满意度调查列表"""
    query = db.query(SatisfactionSurvey)
    if status:
        query = query.filter(SatisfactionSurvey.status == status)
    total = query.count()
    rows = (
        query.order_by(SatisfactionSurvey.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [
            {
                "id": s.id,
                "name": s.name,
                "questionnaireId": s.questionnaire_id,
                "targetGroup": s.target_group,
                "channel": s.channel,
                "scheduleType": s.schedule_type,
                "recurrenceRule": s.recurrence_rule,
                "status": s.status,
                "totalSent": s.total_sent,
                "totalResponded": s.total_responded,
                "avgScore": s.avg_score,
                "responseRate": round(s.total_responded / s.total_sent * 100, 1) if s.total_sent else 0,
                "createdBy": s.created_by,
                "createdAt": s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else None,
                "updatedAt": s.updated_at.strftime("%Y-%m-%d %H:%M") if s.updated_at else None,
            }
            for s in rows
        ],
        "total": total,
    }


# ---- 创建调查 ----

@router.post("/surveys")
def create_survey(
    data: SurveyCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建满意度调查"""
    survey = SatisfactionSurvey(
        name=data.name,
        questionnaire_id=data.questionnaire_id,
        target_group=data.target_group,
        channel=data.channel,
        schedule_type=data.schedule_type,
        recurrence_rule=data.recurrence_rule,
        status="draft",
        created_by=current_user.id,
    )
    db.add(survey)
    db.commit()
    db.refresh(survey)
    logger.info("满意度调查已创建: id=%s, name=%s, by=%s", survey.id, survey.name, current_user.username)
    return {"success": True, "data": {"id": survey.id}}


# ---- 调查详情 ----

@router.get("/surveys/{survey_id}")
def get_survey(
    survey_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取调查详情"""
    survey = db.query(SatisfactionSurvey).filter(SatisfactionSurvey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="调查不存在")
    return {
        "data": {
            "id": survey.id,
            "name": survey.name,
            "questionnaireId": survey.questionnaire_id,
            "targetGroup": survey.target_group,
            "channel": survey.channel,
            "scheduleType": survey.schedule_type,
            "recurrenceRule": survey.recurrence_rule,
            "status": survey.status,
            "totalSent": survey.total_sent,
            "totalResponded": survey.total_responded,
            "avgScore": survey.avg_score,
            "responseRate": round(survey.total_responded / survey.total_sent * 100, 1) if survey.total_sent else 0,
            "createdBy": survey.created_by,
            "createdAt": survey.created_at.strftime("%Y-%m-%d %H:%M") if survey.created_at else None,
            "updatedAt": survey.updated_at.strftime("%Y-%m-%d %H:%M") if survey.updated_at else None,
        }
    }


# ---- 更新调查 ----

@router.put("/surveys/{survey_id}")
def update_survey(
    survey_id: int,
    data: SurveyUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新调查"""
    survey = db.query(SatisfactionSurvey).filter(SatisfactionSurvey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="调查不存在")
    if survey.status not in ("draft", "active"):
        raise HTTPException(status_code=400, detail="已完成或已取消的调查不可编辑")

    if data.name is not None:
        survey.name = data.name
    if data.questionnaire_id is not None:
        survey.questionnaire_id = data.questionnaire_id
    if data.target_group is not None:
        survey.target_group = data.target_group
    if data.channel is not None:
        survey.channel = data.channel
    if data.schedule_type is not None:
        survey.schedule_type = data.schedule_type
    if data.recurrence_rule is not None:
        survey.recurrence_rule = data.recurrence_rule

    db.commit()
    logger.info("满意度调查已更新: id=%s, by=%s", survey_id, current_user.username)
    return {"success": True}


# ---- 激活调查 ----

@router.post("/surveys/{survey_id}/activate")
def activate_survey(
    survey_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """激活调查（设为 active）"""
    survey = db.query(SatisfactionSurvey).filter(SatisfactionSurvey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="调查不存在")
    if survey.status != "draft":
        raise HTTPException(status_code=400, detail="仅草稿状态的调查可激活")

    survey.status = "active"
    db.commit()
    logger.info("满意度调查已激活: id=%s, by=%s", survey_id, current_user.username)
    return {"success": True, "data": {"status": survey.status}}


# ---- 分发调查 ----

@router.post("/surveys/{survey_id}/distribute")
def distribute_survey(
    survey_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """分发调查（增加发送总数）"""
    survey = db.query(SatisfactionSurvey).filter(SatisfactionSurvey.id == survey_id).first()
    if not survey:
        raise HTTPException(status_code=404, detail="调查不存在")
    if survey.status != "active":
        raise HTTPException(status_code=400, detail="仅激活状态的调查可分发")

    # 根据目标人群筛选条件计算人数（简化：从target_group中获取或默认50）
    target_count = 50
    if survey.target_group and isinstance(survey.target_group, dict):
        target_count = survey.target_group.get("count", 50)

    survey.total_sent = (survey.total_sent or 0) + target_count
    db.commit()
    logger.info("满意度调查已分发: id=%s, sent=%s, by=%s", survey_id, target_count, current_user.username)
    return {
        "success": True,
        "data": {
            "distributed": target_count,
            "totalSent": survey.total_sent,
        },
    }


# ---- 整体分析 ----

@router.get("/analytics")
def survey_analytics(
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """满意度调查整体分析"""
    total_surveys = db.query(sa_func.count(SatisfactionSurvey.id)).scalar() or 0
    active_surveys = (
        db.query(sa_func.count(SatisfactionSurvey.id))
        .filter(SatisfactionSurvey.status == "active")
        .scalar() or 0
    )
    completed_surveys = (
        db.query(sa_func.count(SatisfactionSurvey.id))
        .filter(SatisfactionSurvey.status == "completed")
        .scalar() or 0
    )

    # 平均响应率
    surveys_with_sent = (
        db.query(SatisfactionSurvey)
        .filter(SatisfactionSurvey.total_sent > 0)
        .all()
    )
    if surveys_with_sent:
        total_sent_sum = sum(s.total_sent for s in surveys_with_sent)
        total_responded_sum = sum(s.total_responded or 0 for s in surveys_with_sent)
        avg_response_rate = round(total_responded_sum / total_sent_sum * 100, 1) if total_sent_sum else 0
    else:
        avg_response_rate = 0

    # 平均评分
    avg_score = (
        db.query(sa_func.avg(SatisfactionSurvey.avg_score))
        .filter(SatisfactionSurvey.avg_score.isnot(None))
        .scalar()
    )
    avg_score = round(avg_score, 2) if avg_score else 0

    # 趋势数据（最近6个月每月的调查数和平均评分）
    trend = []
    now = datetime.now()
    for i in range(5, -1, -1):
        month_start = (now.replace(day=1) - timedelta(days=i * 30)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1)

        month_count = (
            db.query(sa_func.count(SatisfactionSurvey.id))
            .filter(
                SatisfactionSurvey.created_at >= month_start,
                SatisfactionSurvey.created_at < month_end,
            )
            .scalar() or 0
        )
        month_avg = (
            db.query(sa_func.avg(SatisfactionSurvey.avg_score))
            .filter(
                SatisfactionSurvey.created_at >= month_start,
                SatisfactionSurvey.created_at < month_end,
                SatisfactionSurvey.avg_score.isnot(None),
            )
            .scalar()
        )
        trend.append({
            "month": month_start.strftime("%Y-%m"),
            "count": month_count,
            "avgScore": round(month_avg, 2) if month_avg else None,
        })

    return {
        "data": {
            "totalSurveys": total_surveys,
            "activeSurveys": active_surveys,
            "completedSurveys": completed_surveys,
            "avgResponseRate": avg_response_rate,
            "avgScore": avg_score,
            "trend": trend,
        }
    }
