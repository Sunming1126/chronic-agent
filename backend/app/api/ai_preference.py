"""AI 自动驱动偏好 API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from ..database import get_db
from ..models.ai_preference import AiPreference

router = APIRouter(prefix="/api/ai-preference", tags=["ai-preference"])


class AiPreferenceUpdate(BaseModel):
    auto_drive_enabled: Optional[bool] = None
    daily_summary: Optional[bool] = None
    measurement_reminder: Optional[bool] = None
    medication_reminder: Optional[bool] = None
    education_push: Optional[bool] = None
    follow_up_reminder: Optional[bool] = None
    alert_escalation: Optional[bool] = None
    proactive_chat: Optional[bool] = None
    guide_completed: Optional[bool] = None


def _get_or_create(db: Session, user_id: int) -> AiPreference:
    """获取或创建用户偏好"""
    pref = db.query(AiPreference).filter(AiPreference.user_id == user_id).first()
    if not pref:
        pref = AiPreference(user_id=user_id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


@router.get("/{user_id}")
def get_preference(user_id: int, db: Session = Depends(get_db)):
    """获取 AI 偏好设置"""
    pref = _get_or_create(db, user_id)
    return pref.to_dict()


@router.put("/{user_id}")
def update_preference(user_id: int, data: AiPreferenceUpdate, db: Session = Depends(get_db)):
    """更新 AI 偏好设置"""
    pref = _get_or_create(db, user_id)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(pref, field):
            setattr(pref, field, value)

    db.commit()
    db.refresh(pref)
    return {"message": "偏好已更新", "data": pref.to_dict()}


@router.post("/{user_id}/complete-guide")
def complete_guide(user_id: int, db: Session = Depends(get_db)):
    """标记引导已完成"""
    pref = _get_or_create(db, user_id)
    pref.guide_completed = True
    db.commit()
    return {"message": "引导已完成"}


@router.post("/{user_id}/reset-guide")
def reset_guide(user_id: int, db: Session = Depends(get_db)):
    """重置引导状态（演示用：下次打开页面会重新弹出引导弹窗）"""
    pref = _get_or_create(db, user_id)
    pref.guide_completed = False
    db.commit()
    return {"message": "引导已重置，刷新页面后将重新弹出"}


@router.post("/trigger-daily-jobs")
async def trigger_daily_jobs(db: Session = Depends(get_db)):
    """手动触发每日定时任务（演示用：立即执行每日巡检和患者自管理提醒）"""
    from ..services.scheduled_jobs import generate_daily_summaries, patient_self_management
    results = []
    try:
        await generate_daily_summaries()
        results.append("daily_summary: ok")
    except Exception as e:
        results.append(f"daily_summary: {e}")
    try:
        await patient_self_management()
        results.append("patient_self_management: ok")
    except Exception as e:
        results.append(f"patient_self_management: {e}")
    return {"message": "定时任务已手动触发", "results": results}
