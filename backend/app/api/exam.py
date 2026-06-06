"""体检档案API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional

from ..database.base import get_db
from ..models.exam import ExamReport, ExamDetail
from ..models.user import User

router = APIRouter(prefix="/api/exam", tags=["体检档案"])


def _report_to_dict(report: ExamReport, user: User = None) -> dict:
    """将报告 ORM 对象转为字典"""
    d = {
        "id": report.id,
        "user_id": report.user_id,
        "report_no": report.report_no,
        "exam_date": report.exam_date.strftime("%Y-%m-%d") if report.exam_date else None,
        "exam_type": report.exam_type,
        "overview": report.overview,
        "advice": report.advice,
        "status": report.status,
        "created_at": report.created_at.strftime("%Y-%m-%d %H:%M:%S") if report.created_at else None,
    }
    if user:
        d["name"] = user.name
        d["gender"] = user.gender
        d["age"] = user.age
        d["phone"] = user.phone

    # 汇总关键指标 + 异常项计数
    abnormal_count = 0
    bp_str = None
    bp_abnormal = False
    glucose_str = None
    glucose_abnormal = False
    bmi_str = None
    bmi_abnormal = False

    for det in (report.details or []):
        if det.is_abnormal == 1:
            abnormal_count += 1
        name = (det.item_name or "").strip()
        result = (det.item_result or "").strip()
        if not name or not result:
            continue
        # 血压: 收缩压/舒张压
        if "收缩压" in name or "高压" in name:
            bp_str = result
            if det.is_abnormal == 1:
                bp_abnormal = True
        elif "舒张压" in name or "低压" in name:
            if bp_str:
                bp_str = f"{bp_str}/{result}"
            else:
                bp_str = result
            if det.is_abnormal == 1:
                bp_abnormal = True
        elif "血压" in name and "/" in result:
            bp_str = result
            if det.is_abnormal == 1:
                bp_abnormal = True
        # 空腹血糖
        elif "空腹" in name and "糖" in name or "葡萄糖" in name:
            glucose_str = result
            if det.is_abnormal == 1:
                glucose_abnormal = True
        # BMI
        elif name.upper() == "BMI" or "体质指数" in name:
            bmi_str = result
            if det.is_abnormal == 1:
                bmi_abnormal = True

    d["abnormal_count"] = abnormal_count
    d["bp"] = bp_str
    d["bp_abnormal"] = bp_abnormal
    d["glucose"] = glucose_str
    d["glucose_abnormal"] = glucose_abnormal
    d["bmi"] = bmi_str
    d["bmi_abnormal"] = bmi_abnormal

    return d


def _detail_to_dict(det: ExamDetail) -> dict:
    return {
        "id": det.id,
        "item_code": det.item_code,
        "item_name": det.item_name,
        "item_result": det.item_result,
        "reference_range": det.reference_range,
        "is_abnormal": det.is_abnormal,
        "unit": det.unit,
        "check_doctor": det.check_doctor,
        "check_time": det.check_time.strftime("%Y-%m-%d %H:%M:%S") if det.check_time else None,
    }


@router.get("/list")
def exam_list(
    keyword: Optional[str] = Query(None, description="按姓名/报告编号搜索"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """体检报告分页列表"""
    query = db.query(ExamReport, User).join(User, ExamReport.user_id == User.id)

    if keyword:
        kw = f"%{keyword}%"
        query = query.filter(
            or_(
                User.name.ilike(kw),
                ExamReport.report_no.ilike(kw),
            )
        )

    total = query.count()
    rows = (
        query.order_by(ExamReport.exam_date.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [_report_to_dict(report, user) for report, user in rows]
    return {
        "data": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{report_id}")
def exam_detail(report_id: int, db: Session = Depends(get_db)):
    """体检报告详情（含所有明细项）"""
    report = db.query(ExamReport).filter(ExamReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")

    user = db.query(User).filter(User.id == report.user_id).first()
    result = _report_to_dict(report, user)
    result["details"] = [_detail_to_dict(d) for d in (report.details or [])]
    return {"data": result}


@router.get("/user/{user_id}")
def exam_by_user(user_id: int, db: Session = Depends(get_db)):
    """按用户查体检记录"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    reports = (
        db.query(ExamReport)
        .filter(ExamReport.user_id == user_id)
        .order_by(ExamReport.exam_date.desc())
        .all()
    )
    return {
        "data": [_report_to_dict(r, user) for r in reports],
    }
