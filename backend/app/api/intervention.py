"""干预方案API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import date
import os
import json
import re
import logging

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from ..database.base import get_db
from ..models.intervention import InterventionPlan
from ..models.patient_profile import PatientProfile
from ..models.health_data import BloodGlucose, BloodPressure
from ..models.medication import Medication
from ..models.diet import DietRecord
from ..models.exercise import ExerciseRecord

load_dotenv()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/intervention", tags=["干预方案"])


# --- Pydantic 模型 ---

class InterventionPlanCreate(BaseModel):
    user_id: int
    role: str  # specialist / general / health_manager
    creator_name: Optional[str] = None
    plan_type: str  # medication / diet / exercise / lifestyle / comprehensive
    title: str
    content: Optional[dict] = None
    ai_generated: bool = False
    status: str = "draft"
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class InterventionPlanUpdate(BaseModel):
    status: Optional[str] = None
    content: Optional[dict] = None
    title: Optional[str] = None
    end_date: Optional[date] = None


class AIGenerateRequest(BaseModel):
    user_id: int
    plan_type: str = "comprehensive"  # medication/diet/exercise/comprehensive
    role: str = "doctor"  # doctor/nutritionist/health_manager


plan_type_names = {
    "medication": "用药调整方案",
    "diet": "饮食干预方案",
    "exercise": "运动处方",
    "comprehensive": "综合干预方案",
}

role_names = {
    "doctor": "医生",
    "nutritionist": "营养师",
    "health_manager": "健康管理师",
}


# --- 辅助函数 ---

def _plan_to_dict(p: InterventionPlan) -> dict:
    return {
        "id": p.id,
        "user_id": p.user_id,
        "role": p.role,
        "creator_name": p.creator_name,
        "plan_type": p.plan_type,
        "title": p.title,
        "content": p.content,
        "ai_generated": p.ai_generated,
        "status": p.status,
        "start_date": str(p.start_date) if p.start_date else None,
        "end_date": str(p.end_date) if p.end_date else None,
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
        "updated_at": p.updated_at.strftime("%Y-%m-%d %H:%M:%S") if p.updated_at else None,
    }


# --- API 路由 ---

@router.post("/plan")
def create_plan(data: InterventionPlanCreate, db: Session = Depends(get_db)):
    """创建干预方案"""
    plan = InterventionPlan(
        user_id=data.user_id,
        role=data.role,
        creator_name=data.creator_name,
        plan_type=data.plan_type,
        title=data.title,
        content=data.content,
        ai_generated=data.ai_generated,
        status=data.status,
        start_date=data.start_date or date.today(),
        end_date=data.end_date,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


@router.get("/plan/{user_id}")
def get_plans(user_id: int, role: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db)):
    """获取用户干预方案列表"""
    query = db.query(InterventionPlan).filter(InterventionPlan.user_id == user_id)
    if role:
        query = query.filter(InterventionPlan.role == role)
    if status:
        query = query.filter(InterventionPlan.status == status)
    plans = query.order_by(desc(InterventionPlan.created_at)).all()
    return {"data": [_plan_to_dict(p) for p in plans]}


@router.put("/plan/{plan_id}")
def update_plan(plan_id: int, data: InterventionPlanUpdate, db: Session = Depends(get_db)):
    """更新干预方案"""
    plan = db.query(InterventionPlan).filter(InterventionPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="干预方案不存在")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(plan, key, value)

    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


def _build_patient_context(db: Session, user_id: int) -> str:
    """收集患者上下文信息，用于AI生成方案"""
    sections = []

    # 1. 患者档案
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if profile:
        diseases_str = ", ".join(profile.diseases) if profile.diseases else "未记录"
        risk_factors_str = json.dumps(profile.risk_factors, ensure_ascii=False) if profile.risk_factors else "未记录"
        sections.append(
            f"### 基本档案\n"
            f"- 慢病诊断: {diseases_str}\n"
            f"- 风险等级: {profile.risk_level or '未评估'}\n"
            f"- 危险因素: {risk_factors_str}\n"
            f"- 过敏史: {profile.allergy_history or '无'}\n"
            f"- 病史: {profile.medical_history or '无'}"
        )
    else:
        sections.append("### 基本档案\n暂无患者档案信息")

    # 2. 近期血糖（最近5条）
    glucose_records = (
        db.query(BloodGlucose)
        .filter(BloodGlucose.user_id == user_id)
        .order_by(desc(BloodGlucose.measured_at))
        .limit(5)
        .all()
    )
    if glucose_records:
        glucose_lines = []
        for g in glucose_records:
            time_str = g.measured_at.strftime("%Y-%m-%d %H:%M") if g.measured_at else "未知时间"
            mtype = g.measurement_type.value if g.measurement_type else "未知"
            glucose_lines.append(f"  - {time_str} [{mtype}]: {g.value} mmol/L")
        sections.append("### 近期血糖\n" + "\n".join(glucose_lines))
    else:
        sections.append("### 近期血糖\n暂无血糖记录")

    # 3. 近期血压（最近5条）
    bp_records = (
        db.query(BloodPressure)
        .filter(BloodPressure.user_id == user_id)
        .order_by(desc(BloodPressure.measured_at))
        .limit(5)
        .all()
    )
    if bp_records:
        bp_lines = []
        for bp in bp_records:
            time_str = bp.measured_at.strftime("%Y-%m-%d %H:%M") if bp.measured_at else "未知时间"
            hr_str = f", 心率{bp.heart_rate}bpm" if bp.heart_rate else ""
            bp_lines.append(f"  - {time_str}: {bp.systolic}/{bp.diastolic} mmHg{hr_str}")
        sections.append("### 近期血压\n" + "\n".join(bp_lines))
    else:
        sections.append("### 近期血压\n暂无血压记录")

    # 4. 当前用药
    medications = (
        db.query(Medication)
        .filter(Medication.user_id == user_id, Medication.is_active == True)
        .all()
    )
    if medications:
        med_lines = []
        for m in medications:
            med_lines.append(f"  - {m.name} {m.dosage or ''} {m.frequency or ''} (用途: {m.purpose or '未记录'})")
        sections.append("### 当前用药\n" + "\n".join(med_lines))
    else:
        sections.append("### 当前用药\n暂无用药记录")

    # 5. 近期饮食（最近3条）
    diet_records = (
        db.query(DietRecord)
        .filter(DietRecord.user_id == user_id)
        .order_by(desc(DietRecord.meal_time))
        .limit(3)
        .all()
    )
    if diet_records:
        diet_lines = []
        for d in diet_records:
            time_str = d.meal_time.strftime("%Y-%m-%d %H:%M") if d.meal_time else "未知时间"
            items_str = json.dumps(d.food_items, ensure_ascii=False) if d.food_items else "未记录"
            diet_lines.append(
                f"  - {time_str} [{d.meal_type}]: {items_str}, "
                f"热量{d.total_calories or 0}kcal, 碳水{d.total_carbs or 0}g"
            )
        sections.append("### 近期饮食\n" + "\n".join(diet_lines))
    else:
        sections.append("### 近期饮食\n暂无饮食记录")

    # 6. 近期运动（最近3条）
    exercise_records = (
        db.query(ExerciseRecord)
        .filter(ExerciseRecord.user_id == user_id)
        .order_by(desc(ExerciseRecord.exercise_time))
        .limit(3)
        .all()
    )
    if exercise_records:
        exercise_lines = []
        for e in exercise_records:
            time_str = e.exercise_time.strftime("%Y-%m-%d %H:%M") if e.exercise_time else "未知时间"
            exercise_lines.append(
                f"  - {time_str}: {e.exercise_type} {e.duration}分钟, "
                f"强度{e.intensity}, 消耗{e.calories_burned or 0}kcal"
            )
        sections.append("### 近期运动\n" + "\n".join(exercise_lines))
    else:
        sections.append("### 近期运动\n暂无运动记录")

    return "\n\n".join(sections)


@router.post("/ai-generate")
async def ai_generate_intervention(data: AIGenerateRequest, db: Session = Depends(get_db)):
    """AI生成干预方案"""
    # 验证plan_type
    if data.plan_type not in plan_type_names:
        raise HTTPException(status_code=400, detail=f"不支持的方案类型: {data.plan_type}")

    # 收集患者上下文
    patient_context = _build_patient_context(db, data.user_id)
    role_name = role_names.get(data.role, data.role)
    type_name = plan_type_names[data.plan_type]

    # 构建prompt
    prompt = f"""你是一位经验丰富的{role_name}，擅长慢病管理。请根据以下患者信息，生成一份{type_name}。

## 患者信息
{patient_context}

## 要求
请以JSON格式返回方案，包含以下字段：
- title: 方案标题（简洁明确）
- summary: 方案摘要（50字以内）
- content: 方案详情（根据方案类型组织内容，使用结构化的JSON对象）
- precautions: 注意事项列表（字符串数组）
- goals: 目标列表（字符串数组）

请确保方案内容专业、具体、可执行，适合患者的实际情况。
只返回JSON，不要包含其他文字说明或markdown代码块标记。"""

    try:
        # 初始化LLM
        from ..core.llm import create_llm
        llm = create_llm()

        response = await llm.ainvoke(prompt)
        content = response.content.strip()

        # 尝试从响应中提取JSON
        # 处理可能被markdown代码块包裹的情况
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        if json_match:
            content = json_match.group(1).strip()

        try:
            ai_result = json.loads(content)
        except json.JSONDecodeError:
            # 如果无法解析JSON，将原始内容作为content字段返回
            logger.warning("AI返回内容无法解析为JSON，使用原始内容")
            ai_result = {
                "title": f"{type_name} - AI生成",
                "summary": "AI生成的干预方案（原始文本）",
                "content": content,
                "precautions": [],
                "goals": [],
            }

        # 确保必要字段存在
        ai_result.setdefault("title", f"{type_name} - AI生成")
        ai_result.setdefault("summary", "")
        ai_result.setdefault("content", {})
        ai_result.setdefault("precautions", [])
        ai_result.setdefault("goals", [])

        return {
            "success": True,
            "data": ai_result,
        }

    except Exception as e:
        logger.error(f"AI生成干预方案失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"AI生成失败: {str(e)}")
