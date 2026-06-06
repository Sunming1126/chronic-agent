"""随访管理API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date, timedelta
import os
from dotenv import load_dotenv

from ..database.base import get_db
from ..models.follow_up import FollowUpPlan, FollowUpRecord
from ..models.patient_profile import PatientProfile
from ..models.health_data import BloodGlucose, BloodPressure
from ..models.medication import Medication

load_dotenv()

router = APIRouter(prefix="/api/follow-up", tags=["随访管理"])


# --- 随访模板 ---

FOLLOW_UP_TEMPLATES = {
    "hypertension": {"name": "高血压随访计划", "frequency": "quarterly", "template": {
        "vital_signs": ["blood_pressure", "heart_rate", "weight", "bmi"],
        "symptoms": ["头晕", "头痛", "胸闷", "心悸", "视物模糊", "鼻出血"],
        "lifestyle": ["smoking", "drinking", "salt_intake", "exercise_freq"],
        "medication_items": ["adherence", "side_effects", "dose_adjustment"],
        "exam_items": ["血脂", "肾功能", "心电图", "眼底检查"]}},
    "diabetes": {"name": "糖尿病随访计划", "frequency": "quarterly", "template": {
        "vital_signs": ["blood_glucose", "blood_pressure", "weight", "bmi"],
        "symptoms": ["多饮", "多尿", "多食", "体重下降", "视物模糊", "手脚麻木"],
        "lifestyle": ["diet_compliance", "exercise_freq", "smoking"],
        "medication_items": ["adherence", "side_effects", "insulin_adjustment"],
        "exam_items": ["HbA1c", "血脂", "肾功能", "足部检查", "眼底检查"]}},
    "chd": {"name": "冠心病随访计划", "frequency": "monthly", "template": {
        "vital_signs": ["blood_pressure", "heart_rate", "weight"],
        "symptoms": ["胸痛", "胸闷", "气短", "心悸", "水肿"],
        "lifestyle": ["smoking", "drinking", "exercise_freq", "stress_level"],
        "medication_items": ["adherence", "side_effects", "anticoagulant"],
        "exam_items": ["心电图", "心脏超声", "血脂", "凝血功能"]}},
    "copd": {"name": "COPD随访计划", "frequency": "quarterly", "template": {
        "vital_signs": ["blood_pressure", "heart_rate", "spo2"],
        "symptoms": ["咳嗽", "咳痰", "气短", "喘息", "胸闷"],
        "lifestyle": ["smoking", "exercise_freq", "air_quality"],
        "medication_items": ["adherence", "inhaler_technique", "side_effects"],
        "exam_items": ["肺功能", "胸部CT", "血气分析"]}},
}

FREQUENCY_DAYS = {"monthly": 30, "quarterly": 90, "semi_annual": 180}


# --- Pydantic 模型 ---

class FollowUpPlanCreate(BaseModel):
    user_id: int
    disease_type: str
    risk_level: Optional[str] = None
    total_visits: Optional[int] = 4

class FollowUpRecordCreate(BaseModel):
    plan_id: int
    user_id: int
    visit_date: Optional[datetime] = None
    visit_type: str = "scheduled"
    visitor: Optional[str] = None
    vital_signs: Optional[dict] = None
    symptoms: Optional[dict] = None
    lifestyle: Optional[dict] = None
    medication_review: Optional[dict] = None
    exam_results: Optional[dict] = None
    assessment: Optional[str] = None
    ai_suggestion: Optional[str] = None
    notes: Optional[str] = None

class AISuggestRequest(BaseModel):
    user_id: int
    record_id: Optional[int] = None  # if provided, base suggestion on this record
    disease_type: Optional[str] = None


# --- 辅助函数 ---

def _plan_to_dict(p: FollowUpPlan) -> dict:
    return {
        "id": p.id,
        "user_id": p.user_id,
        "plan_name": p.plan_name,
        "disease_type": p.disease_type,
        "frequency": p.frequency,
        "risk_level": p.risk_level,
        "next_follow_date": str(p.next_follow_date) if p.next_follow_date else None,
        "total_visits": p.total_visits,
        "completed_visits": p.completed_visits,
        "status": p.status,
        "template": p.template,
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
    }

def _record_to_dict(r: FollowUpRecord) -> dict:
    return {
        "id": r.id,
        "plan_id": r.plan_id,
        "user_id": r.user_id,
        "visit_date": r.visit_date.strftime("%Y-%m-%d %H:%M:%S") if r.visit_date else None,
        "visit_type": r.visit_type,
        "visitor": r.visitor,
        "vital_signs": r.vital_signs,
        "symptoms": r.symptoms,
        "lifestyle": r.lifestyle,
        "medication_review": r.medication_review,
        "exam_results": r.exam_results,
        "assessment": r.assessment,
        "ai_suggestion": r.ai_suggestion,
        "next_follow_date": str(r.next_follow_date) if r.next_follow_date else None,
        "notes": r.notes,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }


# --- API 路由 ---

@router.get("/templates")
def get_templates():
    """获取随访模板列表"""
    return {"data": FOLLOW_UP_TEMPLATES}


@router.post("/plan")
def create_plan(data: FollowUpPlanCreate, db: Session = Depends(get_db)):
    """根据模板创建随访计划"""
    template_data = FOLLOW_UP_TEMPLATES.get(data.disease_type)
    if not template_data:
        raise HTTPException(status_code=400, detail=f"不支持的病种: {data.disease_type}")

    frequency = template_data["frequency"]
    days = FREQUENCY_DAYS.get(frequency, 90)
    next_date = date.today() + timedelta(days=days)

    plan = FollowUpPlan(
        user_id=data.user_id,
        plan_name=template_data["name"],
        disease_type=data.disease_type,
        frequency=frequency,
        risk_level=data.risk_level,
        next_follow_date=next_date,
        total_visits=data.total_visits or 4,
        template=template_data["template"],
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


@router.get("/plan/{user_id}")
def get_plans(user_id: int, status: Optional[str] = None, db: Session = Depends(get_db)):
    """获取用户随访计划列表"""
    query = db.query(FollowUpPlan).filter(FollowUpPlan.user_id == user_id)
    if status:
        query = query.filter(FollowUpPlan.status == status)
    plans = query.order_by(desc(FollowUpPlan.created_at)).all()
    return {"data": [_plan_to_dict(p) for p in plans]}


@router.post("/record")
def create_record(data: FollowUpRecordCreate, db: Session = Depends(get_db)):
    """创建随访记录，同时更新计划"""
    plan = db.query(FollowUpPlan).filter(FollowUpPlan.id == data.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="随访计划不存在")

    # 计算下次随访日期
    days = FREQUENCY_DAYS.get(plan.frequency, 90)
    next_date = date.today() + timedelta(days=days)

    record = FollowUpRecord(
        plan_id=data.plan_id,
        user_id=data.user_id,
        visit_date=data.visit_date or datetime.now(),
        visit_type=data.visit_type,
        visitor=data.visitor,
        vital_signs=data.vital_signs,
        symptoms=data.symptoms,
        lifestyle=data.lifestyle,
        medication_review=data.medication_review,
        exam_results=data.exam_results,
        assessment=data.assessment,
        ai_suggestion=data.ai_suggestion,
        next_follow_date=next_date,
        notes=data.notes,
    )
    db.add(record)

    # 更新计划
    plan.completed_visits = (plan.completed_visits or 0) + 1
    plan.next_follow_date = next_date
    if plan.completed_visits >= plan.total_visits:
        plan.status = "completed"

    db.commit()
    db.refresh(record)
    return {"success": True, "data": _record_to_dict(record)}


@router.get("/record/{user_id}")
def get_records(user_id: int, plan_id: Optional[int] = None, db: Session = Depends(get_db)):
    """获取随访记录"""
    query = db.query(FollowUpRecord).filter(FollowUpRecord.user_id == user_id)
    if plan_id:
        query = query.filter(FollowUpRecord.plan_id == plan_id)
    records = query.order_by(desc(FollowUpRecord.visit_date)).all()
    return {"data": [_record_to_dict(r) for r in records]}


@router.post("/ai-suggest")
async def ai_suggest_follow_up(data: AISuggestRequest, db: Session = Depends(get_db)):
    """AI生成随访建议"""
    try:
        # 1. 收集患者上下文
        patient_context = ""
        profile = db.query(PatientProfile).filter(PatientProfile.user_id == data.user_id).first()
        if profile:
            disease_names = {
                "hypertension": "高血压", "diabetes": "糖尿病",
                "chd": "冠心病", "copd": "COPD"
            }
            diseases_str = ", ".join([disease_names.get(d, d) for d in (profile.diseases or [])])
            patient_context += f"- 诊断疾病: {diseases_str}\n"
            patient_context += f"- 危险等级: {profile.risk_level or '未评估'}\n"
            if profile.family_history:
                fh = ", ".join([k for k, v in profile.family_history.items() if v])
                patient_context += f"- 家族史: {fh or '无'}\n"
            if profile.risk_factors:
                rf = ", ".join([k for k, v in profile.risk_factors.items() if v])
                patient_context += f"- 危险因素: {rf or '无'}\n"
            if profile.managing_doctor:
                patient_context += f"- 管理医生: {profile.managing_doctor}\n"

        # 获取最近血糖数据
        recent_glucose = db.query(BloodGlucose).filter(
            BloodGlucose.user_id == data.user_id
        ).order_by(desc(BloodGlucose.measured_at)).limit(5).all()
        if recent_glucose:
            glucose_str = ", ".join([f"{g.value}mmol/L({g.measurement_type.value if g.measurement_type else ''})" for g in recent_glucose])
            patient_context += f"- 近期血糖: {glucose_str}\n"

        # 获取最近血压数据
        recent_bp = db.query(BloodPressure).filter(
            BloodPressure.user_id == data.user_id
        ).order_by(desc(BloodPressure.measured_at)).limit(5).all()
        if recent_bp:
            bp_str = ", ".join([f"{bp.systolic}/{bp.diastolic}mmHg" for bp in recent_bp])
            patient_context += f"- 近期血压: {bp_str}\n"

        # 获取当前用药
        medications = db.query(Medication).filter(
            Medication.user_id == data.user_id,
            Medication.is_active == True
        ).all()
        if medications:
            med_str = ", ".join([f"{m.name}({m.dosage or ''} {m.frequency or ''})" for m in medications])
            patient_context += f"- 当前用药: {med_str}\n"

        if not patient_context:
            patient_context = "暂无患者详细信息"

        # 2. 收集随访记录上下文
        record_context = ""
        if data.record_id:
            record = db.query(FollowUpRecord).filter(FollowUpRecord.id == data.record_id).first()
            if record:
                record_context += f"- 随访日期: {record.visit_date}\n"
                record_context += f"- 随访类型: {record.visit_type}\n"
                if record.vital_signs:
                    record_context += f"- 生命体征: {record.vital_signs}\n"
                if record.symptoms:
                    record_context += f"- 症状: {record.symptoms}\n"
                if record.lifestyle:
                    record_context += f"- 生活方式: {record.lifestyle}\n"
                if record.medication_review:
                    record_context += f"- 用药评估: {record.medication_review}\n"
                if record.assessment:
                    assessment_names = {"improved": "好转", "stable": "稳定", "worsened": "恶化", "critical": "危急"}
                    record_context += f"- 病情评估: {assessment_names.get(record.assessment, record.assessment)}\n"
                if record.notes:
                    record_context += f"- 备注: {record.notes}\n"
        else:
            # 获取最近的随访记录
            recent_records = db.query(FollowUpRecord).filter(
                FollowUpRecord.user_id == data.user_id
            ).order_by(desc(FollowUpRecord.visit_date)).limit(3).all()
            if recent_records:
                for r in recent_records:
                    record_context += f"\n### 随访记录 ({r.visit_date})\n"
                    if r.vital_signs:
                        record_context += f"- 生命体征: {r.vital_signs}\n"
                    if r.symptoms:
                        record_context += f"- 症状: {r.symptoms}\n"
                    if r.assessment:
                        record_context += f"- 评估: {r.assessment}\n"
            else:
                record_context = "暂无随访记录"

        # 获取随访计划信息
        plan_context = ""
        plans = db.query(FollowUpPlan).filter(
            FollowUpPlan.user_id == data.user_id,
            FollowUpPlan.status == "active"
        ).all()
        if plans:
            for p in plans:
                plan_context += f"- {p.plan_name}: 频率{p.frequency}, 已完成{p.completed_visits}/{p.total_visits}次, 下次随访{p.next_follow_date}\n"

        # 3. 调用LLM生成建议
        from ..core.llm import create_llm

        llm = create_llm()

        disease_type_name = ""
        if data.disease_type:
            disease_type_name = {"hypertension": "高血压", "diabetes": "糖尿病", "chd": "冠心病", "copd": "COPD"}.get(data.disease_type, data.disease_type)

        prompt = f"""你是一位慢病管理专家。请根据以下患者随访信息，给出专业的随访建议。

## 患者信息
{patient_context}

## 随访计划
{plan_context or '暂无活跃随访计划'}

## 随访记录
{record_context}

{f'## 关注病种: {disease_type_name}' if disease_type_name else ''}

## 请给出以下建议：
1. 当前健康状况评估
2. 建议的下一步措施
3. 随访频率建议
4. 需要关注的警示信号
5. 生活方式调整建议

请用清晰的中文回答，条理分明。"""

        response = await llm.ainvoke(prompt)
        return {"success": True, "data": {"suggestion": response.content}}

    except Exception as e:
        print(f"AI suggest error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"AI建议生成失败: {str(e)}")
