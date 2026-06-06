"""重点人群 API — KeyPopulation.vue"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc
from pydantic import BaseModel
from typing import Optional
from datetime import date

from ..database.base import get_db
from ..models.key_population import KeyPopulationRecord
from ..models.followup_task import FollowUpTaskItem

router = APIRouter(prefix="/api/key-population", tags=["重点人群"])


class RecordUpdate(BaseModel):
    risk_level: Optional[str] = None
    mgmt_status: Optional[str] = None
    tags: Optional[list] = None


class CreateFollowup(BaseModel):
    follow_type: str = "电话随访"
    scheduled_date: Optional[str] = None
    priority: str = "中"
    assignee_name: Optional[str] = None


@router.get("/categories")
def population_categories(db: Session = Depends(get_db)):
    """分类统计"""
    total = db.query(KeyPopulationRecord).filter(KeyPopulationRecord.status == 1).count()

    # 按 crowd_name 分组统计
    rows = (
        db.query(
            KeyPopulationRecord.crowd_name,
            sqlfunc.count(KeyPopulationRecord.id).label("cnt"),
        )
        .filter(KeyPopulationRecord.status == 1, KeyPopulationRecord.crowd_name.isnot(None))
        .group_by(KeyPopulationRecord.crowd_name)
        .all()
    )

    result = [{"label": "全部", "count": total, "category": "all"}]
    for r in rows:
        # 生成英文 category 标识
        cat_map = {
            "高血压": "hypertension",
            "糖尿病": "diabetes",
            "老年人": "elderly",
            "孕产妇": "maternal",
            "儿童": "child",
            "脑卒中": "stroke",
            "冠心病": "chd",
            "心包炎": "pericarditis",
        }
        result.append({
            "label": r.crowd_name,
            "count": r.cnt,
            "category": cat_map.get(r.crowd_name, r.crowd_name),
        })

    return result


@router.get("/list")
def population_list(
    category: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """重点人群列表"""
    q = db.query(KeyPopulationRecord).filter(KeyPopulationRecord.status == 1)

    if category and category != "all":
        # 支持中文或英文category
        cat_reverse = {
            "hypertension": "高血压", "diabetes": "糖尿病",
            "elderly": "老年人", "maternal": "孕产妇", "child": "儿童",
            "stroke": "脑卒中", "chd": "冠心病",
        }
        crowd = cat_reverse.get(category, category)
        q = q.filter(KeyPopulationRecord.crowd_name == crowd)
    if risk_level:
        q = q.filter(KeyPopulationRecord.risk_level == risk_level)
    if keyword:
        q = q.filter(KeyPopulationRecord.name.ilike(f"%{keyword}%"))

    total = q.count()
    rows = q.order_by(KeyPopulationRecord.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in rows:
        items.append({
            "id": r.id,
            "name": r.name,
            "age": r.age,
            "gender": r.gender,
            "crowdName": r.crowd_name,
            "tags": r.tags or [],
            "categories": r.categories or [],
            "riskLevel": r.risk_level,
            "mgmtStatus": r.mgmt_status,
            "lastVisit": r.last_visit_date.strftime("%Y-%m-%d") if r.last_visit_date else None,
            "enrollmentDate": r.enrollment_date.strftime("%Y-%m-%d") if r.enrollment_date else None,
        })
    return {"data": items, "total": total, "page": page, "page_size": page_size}


@router.put("/{record_id}")
def update_record(record_id: int, req: RecordUpdate, db: Session = Depends(get_db)):
    """更新记录"""
    rec = db.query(KeyPopulationRecord).filter(KeyPopulationRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(rec, field, value)
    db.commit()
    return {"message": "更新成功"}


@router.post("/{record_id}/followup")
def create_followup_for_patient(
    record_id: int,
    req: CreateFollowup,
    db: Session = Depends(get_db),
):
    """为该患者创建随访任务"""
    rec = db.query(KeyPopulationRecord).filter(KeyPopulationRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")

    scheduled = date.today()
    if req.scheduled_date:
        scheduled = date.fromisoformat(req.scheduled_date)

    item = FollowUpTaskItem(
        patient_id=rec.user_id or 0,
        patient_name=rec.name,
        scheduled_date=scheduled,
        priority=req.priority,
        follow_type=req.follow_type,
        assignee_name=req.assignee_name,
        status="待处理",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": f"已为{rec.name}创建随访任务"}
