"""体检报告AI解读API — Moonshot/Kimi 视觉直接识别+解读"""

import traceback

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from loguru import logger

from ..database.base import get_db
from ..models.report_interpret import ReportInterpretation
from ..services.ocr_service import ReportVisionService, ALLOWED_CONTENT_TYPES, MAX_FILE_SIZE

router = APIRouter(prefix="/api/report-interpret", tags=["报告AI解读"])

# MIME → 文件类型
_CONTENT_TYPE_MAP = {
    "image/jpeg": "image",
    "image/jpg": "image",
    "image/png": "image",
    "application/pdf": "pdf",
}


@router.get("/history")
def get_history(user_id: int = 0, db: Session = Depends(get_db)):
    """获取解读历史"""
    query = db.query(ReportInterpretation)
    if user_id:
        query = query.filter(ReportInterpretation.user_id == user_id)
    rows = query.order_by(ReportInterpretation.interpret_time.desc()).limit(20).all()
    return {
        "data": [
            {
                "id": r.id,
                "fileName": r.file_name,
                "fileType": r.file_type,
                "status": r.status,
                "summary": r.summary,
                "interpretTime": r.interpret_time.strftime("%Y-%m-%d %H:%M") if r.interpret_time else None,
            }
            for r in rows
        ]
    }


@router.get("/detail/{interpret_id}")
def get_detail(interpret_id: int, db: Session = Depends(get_db)):
    """获取解读详情"""
    r = db.query(ReportInterpretation).filter(ReportInterpretation.id == interpret_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="解读记录不存在")
    return {
        "data": {
            "id": r.id,
            "fileName": r.file_name,
            "fileType": r.file_type,
            "status": r.status,
            "interpretTime": r.interpret_time.strftime("%Y-%m-%d %H:%M") if r.interpret_time else None,
            "overallItems": r.overall_items or [],
            "abnormalItems": r.abnormal_items or [],
            "aiSummary": r.ai_summary or [],
            "summary": r.summary or "",
        }
    }


@router.post("/interpret")
async def interpret_report(
    file: UploadFile = File(...),
    user_id: int = Form(default=1),
    db: Session = Depends(get_db),
):
    """上传体检报告 → Moonshot/Kimi 视觉直接识别+结构化解读"""

    # 1. 校验文件类型
    content_type = file.content_type or ""
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {content_type}，仅支持 JPG/PNG/PDF")

    # 2. 读取文件
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 20MB 限制")

    file_type = _CONTENT_TYPE_MAP.get(content_type, "image")

    # 3. 创建记录（解读中）
    record = ReportInterpretation(
        user_id=user_id,
        file_name=file.filename or "unknown",
        file_type=file_type,
        status="解读中",
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    try:
        # 4. Kimi 视觉一步解读（读图 + 结构化分析）
        logger.info(f"开始 Kimi 视觉解读: {file.filename}, type={content_type}, size={len(file_bytes)}")
        service = ReportVisionService()
        result = service.interpret(file_bytes, content_type)
        logger.info("Kimi 视觉解读完成")

        # 5. 更新记录
        record.status = "已完成"
        record.summary = result.get("summary", "解读完成")
        record.overall_items = result.get("overall_items", [])
        record.abnormal_items = result.get("abnormal_items", [])
        record.ai_summary = result.get("ai_summary", [])
        db.commit()
        db.refresh(record)

        return {
            "data": {
                "id": record.id,
                "interpretTime": record.interpret_time.strftime("%Y-%m-%d %H:%M") if record.interpret_time else None,
                "overallItems": record.overall_items,
                "abnormalItems": record.abnormal_items,
                "aiSummary": record.ai_summary,
                "summary": record.summary,
            }
        }

    except Exception as e:
        logger.error(f"报告解读失败: {e}\n{traceback.format_exc()}")
        record.status = "失败"
        record.summary = f"解读失败: {str(e)[:200]}"
        db.commit()
        raise HTTPException(status_code=500, detail=f"报告解读失败: {str(e)}")
