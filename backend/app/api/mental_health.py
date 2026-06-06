"""心理健康API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.mental_health import MentalAssessment, MentalArticle, MentalIntervention

router = APIRouter(prefix="/api/mental-health", tags=["心理健康"])


# ---- Pydantic ----

class AssessmentCreate(BaseModel):
    user_id: int = 0
    name: str
    type: str
    question_count: int = 0

class ArticleCreate(BaseModel):
    title: str
    category: str
    summary: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None
    cover_color: Optional[str] = None

class InterventionCreate(BaseModel):
    user_id: int = 0
    title: str
    level: str = "一般"
    content: Optional[str] = None
    method: Optional[str] = None
    operator: Optional[str] = None
    follow_up: bool = False


# ---- 心理评估 ----

@router.get("/assessments")
def list_assessments(user_id: int = 0, db: Session = Depends(get_db)):
    """评估记录列表"""
    query = db.query(MentalAssessment)
    if user_id:
        query = query.filter(MentalAssessment.user_id == user_id)
    rows = query.order_by(MentalAssessment.created_at.desc()).all()
    return {
        "data": [
            {
                "id": a.id,
                "name": a.name,
                "type": a.type,
                "questionCount": a.question_count,
                "status": a.status,
                "score": a.score,
                "maxScore": a.max_score,
                "riskLevel": a.risk_level,
                "completedAt": a.completed_at.strftime("%Y-%m-%d %H:%M") if a.completed_at else "",
            }
            for a in rows
        ]
    }


@router.post("/assessments")
def create_assessment(data: AssessmentCreate, db: Session = Depends(get_db)):
    """创建评估任务"""
    scale_info = {
        "PHQ-9": (9, 27), "GAD-7": (7, 21), "PSS-10": (10, 40),
        "PSQI": (19, 21), "SDS": (20, 80), "SAS": (20, 80),
    }
    qc, ms = scale_info.get(data.name.split(" ")[0], (data.question_count, 100))
    a = MentalAssessment(
        user_id=data.user_id,
        name=data.name,
        type=data.type,
        question_count=qc,
        max_score=ms,
        status="未完成",
    )
    db.add(a)
    db.commit()
    return {"success": True, "data": {"id": a.id}}


# ---- 文章 ----

@router.get("/articles")
def list_articles(category: Optional[str] = None, db: Session = Depends(get_db)):
    """文章列表"""
    query = db.query(MentalArticle)
    if category:
        query = query.filter(MentalArticle.category == category)
    rows = query.order_by(MentalArticle.publish_date.desc()).all()
    return {
        "data": [
            {
                "id": a.id,
                "title": a.title,
                "category": a.category,
                "summary": a.summary,
                "content": a.content,
                "author": a.author,
                "coverColor": a.cover_color,
                "readCount": a.read_count,
                "publishDate": a.publish_date.strftime("%Y-%m-%d") if a.publish_date else None,
            }
            for a in rows
        ]
    }


@router.post("/articles")
def create_article(data: ArticleCreate, db: Session = Depends(get_db)):
    """创建文章"""
    a = MentalArticle(
        title=data.title,
        category=data.category,
        summary=data.summary,
        content=data.content,
        author=data.author,
        cover_color=data.cover_color,
    )
    db.add(a)
    db.commit()
    return {"success": True, "data": {"id": a.id}}


@router.put("/articles/{article_id}/read")
def mark_article_read(article_id: int, db: Session = Depends(get_db)):
    """文章阅读+1"""
    a = db.query(MentalArticle).filter(MentalArticle.id == article_id).first()
    if a:
        a.read_count = (a.read_count or 0) + 1
        db.commit()
    return {"success": True}


# ---- 干预记录 ----

@router.get("/interventions")
def list_interventions(user_id: int = 0, db: Session = Depends(get_db)):
    """干预记录列表"""
    query = db.query(MentalIntervention)
    if user_id:
        query = query.filter(MentalIntervention.user_id == user_id)
    rows = query.order_by(MentalIntervention.intervention_time.desc()).all()
    return {
        "data": [
            {
                "id": r.id,
                "time": r.intervention_time.strftime("%Y-%m-%d %H:%M") if r.intervention_time else None,
                "title": r.title,
                "level": r.level,
                "content": r.content,
                "method": r.method,
                "operator": r.operator,
                "followUp": r.follow_up,
            }
            for r in rows
        ]
    }


@router.post("/interventions")
def create_intervention(data: InterventionCreate, db: Session = Depends(get_db)):
    """创建干预记录"""
    r = MentalIntervention(
        user_id=data.user_id,
        title=data.title,
        level=data.level,
        content=data.content,
        method=data.method,
        operator=data.operator,
        follow_up=data.follow_up,
    )
    db.add(r)
    db.commit()
    return {"success": True, "data": {"id": r.id}}
