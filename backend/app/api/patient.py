"""慢病建档API — 专业化版本（兼容旧端点）"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
import random

from ..database.base import get_db
from ..models.patient_profile import (
    PatientProfile, PatientLifestyle, PatientMedicalHistory,
    PatientFamilyHistory, PatientAllergy, PatientLabBaseline,
)
from ..models.user import User
from ..models.evaluation import Complication

router = APIRouter(prefix="/api/patient", tags=["慢病建档"])


# ━━━━━━━━━━━━ Pydantic 模型 ━━━━━━━━━━━━

class PatientProfileCreate(BaseModel):
    """旧版兼容 — 简单 upsert"""
    user_id: int
    diseases: Optional[list] = None
    family_history: Optional[dict] = None
    risk_factors: Optional[dict] = None
    allergy_history: Optional[str] = None
    medical_history: Optional[str] = None
    diagnosis_date: Optional[date] = None
    managing_doctor: Optional[str] = None
    baseline_data: Optional[dict] = None


class StepData(BaseModel):
    """分步保存统一载体"""
    data: dict


class LifestyleIn(BaseModel):
    smoking_status: Optional[str] = None
    smoking_daily: Optional[int] = None
    smoking_years: Optional[int] = None
    quit_date: Optional[date] = None
    drinking_status: Optional[str] = None
    alcohol_type: Optional[str] = None
    drinking_amount: Optional[str] = None
    exercise_frequency: Optional[str] = None
    exercise_duration: Optional[int] = None
    exercise_type: Optional[str] = None
    diet_taste: Optional[str] = None
    salt_intake: Optional[str] = None
    staple_food: Optional[str] = None
    sleep_quality: Optional[str] = None
    sleep_hours: Optional[float] = None
    mental_status: Optional[str] = None


class MedicalHistoryIn(BaseModel):
    history_type: str = "disease"
    disease_name: str
    diagnosis_year: Optional[int] = None
    treatment: Optional[str] = None
    is_current: bool = True


class FamilyHistoryIn(BaseModel):
    relationship_type: str
    disease_name: str
    note: Optional[str] = None


class AllergyIn(BaseModel):
    allergen_type: str = "drug"
    allergen_name: str
    reaction: Optional[str] = None
    severity: Optional[str] = "moderate"


class LabBaselineIn(BaseModel):
    hemoglobin: Optional[float] = None
    wbc: Optional[float] = None
    platelet: Optional[float] = None
    fpg: Optional[float] = None
    ppg: Optional[float] = None
    hba1c: Optional[float] = None
    tc: Optional[float] = None
    tg: Optional[float] = None
    ldl_c: Optional[float] = None
    hdl_c: Optional[float] = None
    creatinine: Optional[float] = None
    bun: Optional[float] = None
    egfr: Optional[float] = None
    uric_acid: Optional[float] = None
    urine_protein: Optional[str] = None
    urine_glucose: Optional[str] = None
    urine_ketone: Optional[str] = None
    uacr: Optional[float] = None
    ecg: Optional[str] = None
    ecg_note: Optional[str] = None
    chest_xray: Optional[str] = None
    chest_xray_note: Optional[str] = None
    fundoscopy: Optional[str] = None
    fundoscopy_note: Optional[str] = None
    foot_exam: Optional[str] = None
    foot_exam_note: Optional[str] = None
    exam_date: Optional[date] = None


# ━━━━━━━━━━━━ 工具函数 ━━━━━━━━━━━━

def _generate_profile_no() -> str:
    """生成档案编号: CDC-YYYYMMDD-XXXXX"""
    today = datetime.now().strftime("%Y%m%d")
    seq = random.randint(10000, 99999)
    return f"CDC-{today}-{seq}"


def _ensure_profile(user_id: int, db: Session) -> PatientProfile:
    """获取或创建 profile"""
    p = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if not p:
        p = PatientProfile(user_id=user_id, completed_steps=[])
        db.add(p)
        db.flush()
    return p


def _mark_step(profile: PatientProfile, step_no: int):
    """标记某步骤已完成"""
    steps = list(profile.completed_steps or [])
    if step_no not in steps:
        steps.append(step_no)
        steps.sort()
    profile.completed_steps = steps


def _lifestyle_dict(ls):
    if not ls:
        return None
    return {
        "smoking_status": ls.smoking_status,
        "smoking_daily": ls.smoking_daily,
        "smoking_years": ls.smoking_years,
        "quit_date": str(ls.quit_date) if ls.quit_date else None,
        "drinking_status": ls.drinking_status,
        "alcohol_type": ls.alcohol_type,
        "drinking_amount": ls.drinking_amount,
        "exercise_frequency": ls.exercise_frequency,
        "exercise_duration": ls.exercise_duration,
        "exercise_type": ls.exercise_type,
        "diet_taste": ls.diet_taste,
        "salt_intake": ls.salt_intake,
        "staple_food": ls.staple_food,
        "sleep_quality": ls.sleep_quality,
        "sleep_hours": ls.sleep_hours,
        "mental_status": ls.mental_status,
    }


def _lab_dict(lb):
    if not lb:
        return None
    return {c.name: getattr(lb, c.name) for c in lb.__table__.columns
            if c.name not in ("id", "profile_id", "created_at", "updated_at")}


def _profile_to_dict(p: PatientProfile, include_sub=True) -> dict:
    """主表 → dict（含可选子表）"""
    d = {
        "id": p.id,
        "user_id": p.user_id,
        "diseases": p.diseases,
        "family_history": p.family_history,
        "risk_factors": p.risk_factors,
        "allergy_history": p.allergy_history,
        "medical_history": p.medical_history,
        "diagnosis_date": str(p.diagnosis_date) if p.diagnosis_date else None,
        "managing_doctor": p.managing_doctor,
        "risk_level": p.risk_level,
        "baseline_data": p.baseline_data,
        # 新字段
        "id_card_no": p.id_card_no,
        "birth_date": str(p.birth_date) if p.birth_date else None,
        "ethnicity": p.ethnicity,
        "education_level": p.education_level,
        "occupation": p.occupation,
        "marital_status": p.marital_status,
        "insurance_type": p.insurance_type,
        "home_address": p.home_address,
        "emergency_contact": p.emergency_contact,
        "emergency_contact_phone": p.emergency_contact_phone,
        "diabetes_type": p.diabetes_type,
        "hypertension_grade": p.hypertension_grade,
        "diagnosis_hospital": p.diagnosis_hospital,
        "initial_indicators": p.initial_indicators,
        "weight": p.weight,
        "bmi": p.bmi,
        "waist_circumference": p.waist_circumference,
        "hip_circumference": p.hip_circumference,
        "baseline_sbp": p.baseline_sbp,
        "baseline_dbp": p.baseline_dbp,
        "baseline_heart_rate": p.baseline_heart_rate,
        "heart_rhythm": p.heart_rhythm,
        "profile_no": p.profile_no,
        "managing_institution": p.managing_institution,
        "management_level": p.management_level,
        "enrollment_date": str(p.enrollment_date) if p.enrollment_date else None,
        "next_followup_date": str(p.next_followup_date) if p.next_followup_date else None,
        "control_targets": p.control_targets,
        "completed_steps": p.completed_steps or [],
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
        "updated_at": p.updated_at.strftime("%Y-%m-%d %H:%M:%S") if p.updated_at else None,
    }
    if include_sub:
        d["lifestyle"] = _lifestyle_dict(p.lifestyle)
        d["medical_histories"] = [
            {"id": h.id, "history_type": h.history_type, "disease_name": h.disease_name,
             "diagnosis_year": h.diagnosis_year, "treatment": h.treatment, "is_current": h.is_current}
            for h in (p.medical_histories or [])
        ]
        d["family_histories"] = [
            {"id": h.id, "relationship_type": h.relationship_type,
             "disease_name": h.disease_name, "note": h.note}
            for h in (p.family_histories or [])
        ]
        d["allergies"] = [
            {"id": a.id, "allergen_type": a.allergen_type, "allergen_name": a.allergen_name,
             "reaction": a.reaction, "severity": a.severity}
            for a in (p.allergies or [])
        ]
        d["lab_baseline"] = _lab_dict(p.lab_baseline)
    return d


# ━━━━━━━━━━━━ 旧端点（兼容） ━━━━━━━━━━━━

def _calculate_risk_level(diseases=None, family_history=None, risk_factors=None) -> str:
    score = 0
    if diseases:
        count = len(diseases)
        if count >= 3:
            score += 30
        elif count >= 2:
            score += 20
    if family_history:
        positive_count = sum(1 for v in family_history.values() if v)
        if positive_count >= 2:
            score += 20
        elif positive_count >= 1:
            score += 10
    if risk_factors:
        if risk_factors.get("smoking"):
            score += 15
        if risk_factors.get("drinking"):
            score += 10
        if risk_factors.get("sedentary"):
            score += 10
        if risk_factors.get("high_salt"):
            score += 10
        if risk_factors.get("obesity"):
            score += 15
    if score < 30:
        return "low"
    elif score < 60:
        return "medium"
    elif score < 80:
        return "high"
    return "critical"


@router.post("/profile")
def create_or_update_profile(data: PatientProfileCreate, db: Session = Depends(get_db)):
    """创建或更新慢病档案（旧版兼容 upsert）"""
    risk_level = _calculate_risk_level(data.diseases, data.family_history, data.risk_factors)
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == data.user_id).first()
    if profile:
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(profile, key, value)
        profile.risk_level = risk_level
    else:
        profile = PatientProfile(
            user_id=data.user_id,
            diseases=data.diseases,
            family_history=data.family_history,
            risk_factors=data.risk_factors,
            allergy_history=data.allergy_history,
            medical_history=data.medical_history,
            diagnosis_date=data.diagnosis_date,
            managing_doctor=data.managing_doctor,
            risk_level=risk_level,
            baseline_data=data.baseline_data,
            completed_steps=[],
        )
        db.add(profile)
    db.commit()
    db.refresh(profile)
    return {"success": True, "data": _profile_to_dict(profile, include_sub=False)}


@router.get("/profile/{user_id}")
def get_profile(user_id: int, db: Session = Depends(get_db)):
    """获取患者完整档案（含所有子表 + 用户信息 + 建档进度）"""
    profile = (
        db.query(PatientProfile)
        .options(
            joinedload(PatientProfile.lifestyle),
            joinedload(PatientProfile.medical_histories),
            joinedload(PatientProfile.family_histories),
            joinedload(PatientProfile.allergies),
            joinedload(PatientProfile.lab_baseline),
        )
        .filter(PatientProfile.user_id == user_id)
        .first()
    )
    if not profile:
        return {"data": None, "message": "暂无建档信息"}

    user = db.query(User).filter(User.id == user_id).first()
    result = _profile_to_dict(profile)
    if user:
        result["user_info"] = {
            "name": user.name,
            "age": user.age,
            "gender": user.gender,
            "phone": user.phone,
            "height": user.height,
        }
    # 进度
    completed = profile.completed_steps or []
    result["progress"] = {
        "completed_steps": completed,
        "total_steps": 8,
        "percent": round(len(completed) / 8 * 100),
    }
    return {"data": result}


@router.get("/risk-factors/{user_id}")
def get_risk_factors(user_id: int, db: Session = Depends(get_db)):
    """旧版风险因子评分详情（兼容）"""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="未找到该用户的慢病档案")

    factors = []
    score = 0
    diseases = profile.diseases or []
    disease_count = len(diseases)
    ds = 30 if disease_count >= 3 else (20 if disease_count >= 2 else 0)
    factors.append({"factor": "diseases_count", "label": "慢病种类", "value": disease_count, "score": ds})
    score += ds

    family_history = profile.family_history or {}
    positive_count = sum(1 for v in family_history.values() if v)
    fs = 20 if positive_count >= 2 else (10 if positive_count >= 1 else 0)
    factors.append({"factor": "family_history", "label": "家族史", "value": positive_count, "score": fs})
    score += fs

    risk_factors = profile.risk_factors or {}
    for key, label, pts in [
        ("smoking", "吸烟", 15), ("drinking", "饮酒", 10),
        ("sedentary", "久坐不动", 10), ("high_salt", "高盐饮食", 10), ("obesity", "肥胖", 15),
    ]:
        val = risk_factors.get(key, False)
        s = pts if val else 0
        factors.append({"factor": key, "label": label, "value": val, "score": s})
        score += s

    level = "low" if score < 30 else ("medium" if score < 60 else ("high" if score < 80 else "critical"))
    return {"data": {"user_id": user_id, "total_score": score, "risk_level": level, "factors": factors}}


# ━━━━━━━━━━━━ 身份证查档 ━━━━━━━━━━━━

@router.get("/lookup")
def lookup_by_id_card(id_card_no: str, db: Session = Depends(get_db)):
    """根据身份证号查找已有档案（供 AI 建档引导使用）"""
    profile = db.query(PatientProfile).filter(
        PatientProfile.id_card_no == id_card_no
    ).first()
    if not profile:
        return {"data": None, "message": "未找到该身份证号对应的档案"}
    user = db.query(User).filter(User.id == profile.user_id).first()
    result = _profile_to_dict(profile, include_sub=False)
    if user:
        result["user_info"] = {
            "name": user.name, "age": user.age,
            "gender": user.gender, "phone": user.phone,
        }
    return {"data": result}


# ━━━━━━━━━━━━ 新端点：分步保存 ━━━━━━━━━━━━

# Step 1-3, 8 的字段映射（直接写入主表）
STEP_FIELDS = {
    1: [
        "id_card_no", "birth_date", "ethnicity", "education_level",
        "occupation", "marital_status", "insurance_type", "home_address",
        "emergency_contact", "emergency_contact_phone",
    ],
    2: [
        "diseases", "diabetes_type", "hypertension_grade",
        "diagnosis_date", "diagnosis_hospital", "initial_indicators",
    ],
    3: [
        "weight", "bmi", "waist_circumference", "hip_circumference",
        "baseline_sbp", "baseline_dbp", "baseline_heart_rate", "heart_rhythm",
    ],
    8: [
        "managing_doctor", "managing_institution", "management_level",
        "enrollment_date", "next_followup_date", "control_targets",
    ],
}


@router.put("/profile/{user_id}/step/{step_no}")
def save_step(user_id: int, step_no: int, body: StepData, db: Session = Depends(get_db)):
    """分步保存建档数据 (step 1-8)"""
    if step_no < 1 or step_no > 8:
        raise HTTPException(status_code=400, detail="step_no 必须在 1-8 之间")

    profile = _ensure_profile(user_id, db)
    data = body.data

    # Step 1/2/3/8 → 主表字段
    if step_no in STEP_FIELDS:
        for field in STEP_FIELDS[step_no]:
            if field in data:
                val = data[field]
                setattr(profile, field, val)

    # Step 4 → PatientLifestyle 子表
    elif step_no == 4:
        ls = profile.lifestyle
        if not ls:
            ls = PatientLifestyle(profile_id=profile.id)
            db.add(ls)
        for k, v in data.items():
            if hasattr(ls, k):
                setattr(ls, k, v)

    # Step 5 → medical_histories + family_histories (批量替换)
    elif step_no == 5:
        # 既往病史
        if "medical_histories" in data:
            db.query(PatientMedicalHistory).filter(
                PatientMedicalHistory.profile_id == profile.id
            ).delete()
            for item in data["medical_histories"]:
                db.add(PatientMedicalHistory(profile_id=profile.id, **item))
        # 家族史
        if "family_histories" in data:
            db.query(PatientFamilyHistory).filter(
                PatientFamilyHistory.profile_id == profile.id
            ).delete()
            for item in data["family_histories"]:
                db.add(PatientFamilyHistory(profile_id=profile.id, **item))

    # Step 6 → allergies (批量替换)
    elif step_no == 6:
        if "allergies" in data:
            db.query(PatientAllergy).filter(
                PatientAllergy.profile_id == profile.id
            ).delete()
            for item in data["allergies"]:
                db.add(PatientAllergy(profile_id=profile.id, **item))

    # Step 7 → PatientLabBaseline
    elif step_no == 7:
        lb = profile.lab_baseline
        if not lb:
            lb = PatientLabBaseline(profile_id=profile.id)
            db.add(lb)
        for k, v in data.items():
            if hasattr(lb, k):
                setattr(lb, k, v)

    # 首次保存时自动生成档案编号
    if not profile.profile_no:
        profile.profile_no = _generate_profile_no()

    _mark_step(profile, step_no)

    db.commit()
    db.refresh(profile)
    return {"success": True, "step": step_no, "profile_no": profile.profile_no,
            "completed_steps": profile.completed_steps}


# ━━━━━━━━━━━━ 建档进度 ━━━━━━━━━━━━

@router.get("/profile/{user_id}/progress")
def get_progress(user_id: int, db: Session = Depends(get_db)):
    """获取建档进度"""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if not profile:
        return {"data": {"completed_steps": [], "total_steps": 8, "percent": 0}}
    completed = profile.completed_steps or []
    return {"data": {
        "completed_steps": completed,
        "total_steps": 8,
        "percent": round(len(completed) / 8 * 100),
    }}


# ━━━━━━━━━━━━ 子表 CRUD ━━━━━━━━━━━━

# --- 生活方式 ---

@router.post("/lifestyle/{profile_id}")
def save_lifestyle(profile_id: int, data: LifestyleIn, db: Session = Depends(get_db)):
    ls = db.query(PatientLifestyle).filter(PatientLifestyle.profile_id == profile_id).first()
    if not ls:
        ls = PatientLifestyle(profile_id=profile_id)
        db.add(ls)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(ls, k, v)
    db.commit()
    db.refresh(ls)
    return {"success": True, "data": _lifestyle_dict(ls)}


@router.get("/lifestyle/{profile_id}")
def get_lifestyle(profile_id: int, db: Session = Depends(get_db)):
    ls = db.query(PatientLifestyle).filter(PatientLifestyle.profile_id == profile_id).first()
    return {"data": _lifestyle_dict(ls)}


@router.delete("/lifestyle/{profile_id}")
def delete_lifestyle(profile_id: int, db: Session = Depends(get_db)):
    db.query(PatientLifestyle).filter(PatientLifestyle.profile_id == profile_id).delete()
    db.commit()
    return {"success": True}


# --- 既往病史 ---

@router.post("/medical-history")
def add_medical_history(data: MedicalHistoryIn, profile_id: int = None, db: Session = Depends(get_db)):
    if not profile_id:
        raise HTTPException(status_code=400, detail="缺少 profile_id")
    h = PatientMedicalHistory(profile_id=profile_id, **data.model_dump())
    db.add(h)
    db.commit()
    db.refresh(h)
    return {"success": True, "data": {"id": h.id}}


@router.get("/medical-history")
def list_medical_history(profile_id: int, db: Session = Depends(get_db)):
    rows = db.query(PatientMedicalHistory).filter(
        PatientMedicalHistory.profile_id == profile_id
    ).all()
    return {"data": [
        {"id": r.id, "history_type": r.history_type, "disease_name": r.disease_name,
         "diagnosis_year": r.diagnosis_year, "treatment": r.treatment, "is_current": r.is_current}
        for r in rows
    ]}


@router.delete("/medical-history/{item_id}")
def delete_medical_history(item_id: int, db: Session = Depends(get_db)):
    db.query(PatientMedicalHistory).filter(PatientMedicalHistory.id == item_id).delete()
    db.commit()
    return {"success": True}


# --- 家族史 ---

@router.post("/family-history")
def add_family_history(data: FamilyHistoryIn, profile_id: int = None, db: Session = Depends(get_db)):
    if not profile_id:
        raise HTTPException(status_code=400, detail="缺少 profile_id")
    h = PatientFamilyHistory(profile_id=profile_id, **data.model_dump())
    db.add(h)
    db.commit()
    db.refresh(h)
    return {"success": True, "data": {"id": h.id}}


@router.get("/family-history")
def list_family_history(profile_id: int, db: Session = Depends(get_db)):
    rows = db.query(PatientFamilyHistory).filter(
        PatientFamilyHistory.profile_id == profile_id
    ).all()
    return {"data": [
        {"id": r.id, "relationship_type": r.relationship_type,
         "disease_name": r.disease_name, "note": r.note}
        for r in rows
    ]}


@router.delete("/family-history/{item_id}")
def delete_family_history(item_id: int, db: Session = Depends(get_db)):
    db.query(PatientFamilyHistory).filter(PatientFamilyHistory.id == item_id).delete()
    db.commit()
    return {"success": True}


# --- 过敏记录 ---

@router.post("/allergy")
def add_allergy(data: AllergyIn, profile_id: int = None, db: Session = Depends(get_db)):
    if not profile_id:
        raise HTTPException(status_code=400, detail="缺少 profile_id")
    a = PatientAllergy(profile_id=profile_id, **data.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"success": True, "data": {"id": a.id}}


@router.get("/allergy")
def list_allergy(profile_id: int, db: Session = Depends(get_db)):
    rows = db.query(PatientAllergy).filter(PatientAllergy.profile_id == profile_id).all()
    return {"data": [
        {"id": r.id, "allergen_type": r.allergen_type, "allergen_name": r.allergen_name,
         "reaction": r.reaction, "severity": r.severity}
        for r in rows
    ]}


@router.delete("/allergy/{item_id}")
def delete_allergy(item_id: int, db: Session = Depends(get_db)):
    db.query(PatientAllergy).filter(PatientAllergy.id == item_id).delete()
    db.commit()
    return {"success": True}


# --- 辅助检查基线 ---

@router.post("/lab-baseline/{profile_id}")
def save_lab_baseline(profile_id: int, data: LabBaselineIn, db: Session = Depends(get_db)):
    lb = db.query(PatientLabBaseline).filter(PatientLabBaseline.profile_id == profile_id).first()
    if not lb:
        lb = PatientLabBaseline(profile_id=profile_id)
        db.add(lb)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(lb, k, v)
    db.commit()
    db.refresh(lb)
    return {"success": True, "data": _lab_dict(lb)}


@router.get("/lab-baseline/{profile_id}")
def get_lab_baseline(profile_id: int, db: Session = Depends(get_db)):
    lb = db.query(PatientLabBaseline).filter(PatientLabBaseline.profile_id == profile_id).first()
    return {"data": _lab_dict(lb)}


# ━━━━━━━━━━━━ 增强版风险评估 (100分制, 7维度) ━━━━━━━━━━━━

@router.get("/risk-assessment/{user_id}")
def get_risk_assessment(user_id: int, db: Session = Depends(get_db)):
    """综合风险评估 — 100 分制，7 个维度"""
    profile = (
        db.query(PatientProfile)
        .options(
            joinedload(PatientProfile.lifestyle),
            joinedload(PatientProfile.family_histories),
            joinedload(PatientProfile.lab_baseline),
        )
        .filter(PatientProfile.user_id == user_id)
        .first()
    )
    if not profile:
        raise HTTPException(status_code=404, detail="未找到该用户的慢病档案")

    user = db.query(User).filter(User.id == user_id).first()
    dimensions = []
    total = 0

    # 1. 疾病负担 (0-20)
    diseases = profile.diseases or []
    d_score = 0
    if len(diseases) >= 3:
        d_score = 20
    elif len(diseases) == 2:
        d_score = 12
    elif len(diseases) == 1:
        d_score = 6
    # 高危病种加分
    high_risk = {"chd", "stroke", "ckd"}
    for dis in diseases:
        if dis in high_risk:
            d_score = min(20, d_score + 3)
    dimensions.append({"name": "疾病负担", "max": 20, "score": d_score, "detail": f"{len(diseases)} 种慢病"})
    total += d_score

    # 2. 年龄因素 (0-10)
    age = user.age if user else 0
    a_score = 0
    if age >= 80:
        a_score = 10
    elif age >= 70:
        a_score = 8
    elif age >= 60:
        a_score = 5
    elif age >= 50:
        a_score = 3
    dimensions.append({"name": "年龄因素", "max": 10, "score": a_score, "detail": f"{age} 岁"})
    total += a_score

    # 3. 生活方式 (0-20)
    ls = profile.lifestyle
    l_score = 0
    l_details = []
    if ls:
        if ls.smoking_status == "current":
            l_score += 5
            l_details.append("吸烟中")
        elif ls.smoking_status == "quit":
            l_score += 1
        if ls.drinking_status == "regular":
            l_score += 4
            l_details.append("经常饮酒")
        elif ls.drinking_status == "occasional":
            l_score += 1
        if ls.exercise_frequency in (None, "none"):
            l_score += 4
            l_details.append("缺乏运动")
        elif ls.exercise_frequency == "1-2":
            l_score += 2
        if ls.salt_intake == "high":
            l_score += 3
            l_details.append("高盐饮食")
        if ls.sleep_quality == "poor":
            l_score += 2
            l_details.append("睡眠差")
        if ls.mental_status in ("poor", "anxious", "depressed"):
            l_score += 2
            l_details.append("精神状态欠佳")
    else:
        # 兼容旧数据
        rf = profile.risk_factors or {}
        if rf.get("smoking"):
            l_score += 5
        if rf.get("drinking"):
            l_score += 4
        if rf.get("sedentary"):
            l_score += 4
        if rf.get("high_salt"):
            l_score += 3
    l_score = min(20, l_score)
    dimensions.append({"name": "生活方式", "max": 20, "score": l_score,
                        "detail": "、".join(l_details) if l_details else "暂无数据"})
    total += l_score

    # 4. 体格指标 (0-10)
    p_score = 0
    p_details = []
    if profile.bmi:
        if profile.bmi >= 30:
            p_score += 4
            p_details.append(f"BMI {profile.bmi} (肥胖)")
        elif profile.bmi >= 28:
            p_score += 3
            p_details.append(f"BMI {profile.bmi} (超重)")
        elif profile.bmi >= 24:
            p_score += 1
    if profile.waist_circumference:
        # 男性≥90cm 女性≥85cm (简化: >88)
        if profile.waist_circumference >= 90:
            p_score += 3
            p_details.append(f"腰围 {profile.waist_circumference}cm")
    if profile.baseline_sbp and profile.baseline_sbp >= 160:
        p_score += 3
        p_details.append(f"收缩压 {profile.baseline_sbp}mmHg")
    elif profile.baseline_sbp and profile.baseline_sbp >= 140:
        p_score += 1
    p_score = min(10, p_score)
    dimensions.append({"name": "体格指标", "max": 10, "score": p_score,
                        "detail": "、".join(p_details) if p_details else "暂无数据"})
    total += p_score

    # 5. 实验室指标 (0-15)
    lb = profile.lab_baseline
    lab_score = 0
    lab_details = []
    if lb:
        if lb.hba1c and lb.hba1c >= 9:
            lab_score += 5
            lab_details.append(f"HbA1c {lb.hba1c}%")
        elif lb.hba1c and lb.hba1c >= 7:
            lab_score += 2
        if lb.ldl_c and lb.ldl_c >= 4.9:
            lab_score += 4
            lab_details.append(f"LDL-C {lb.ldl_c}")
        elif lb.ldl_c and lb.ldl_c >= 3.4:
            lab_score += 2
        if lb.egfr and lb.egfr < 60:
            lab_score += 4
            lab_details.append(f"eGFR {lb.egfr}")
        elif lb.egfr and lb.egfr < 90:
            lab_score += 1
        if lb.urine_protein and lb.urine_protein not in ("-", None):
            lab_score += 2
            lab_details.append(f"尿蛋白 {lb.urine_protein}")
    lab_score = min(15, lab_score)
    dimensions.append({"name": "实验室指标", "max": 15, "score": lab_score,
                        "detail": "、".join(lab_details) if lab_details else "暂无数据"})
    total += lab_score

    # 6. 并发症 (0-15)
    comps = db.query(Complication).filter(
        Complication.user_id == user_id, Complication.status == "active"
    ).all()
    comp_count = len(comps)
    c_score = min(15, comp_count * 5)
    dimensions.append({"name": "并发症", "max": 15, "score": c_score,
                        "detail": f"{comp_count} 项活跃并发症"})
    total += c_score

    # 7. 家族史 (0-10)
    fh_list = profile.family_histories or []
    fh_score = 0
    if fh_list:
        fh_diseases = set(h.disease_name for h in fh_list)
        user_diseases = set(diseases)
        overlap = fh_diseases & user_diseases
        fh_score += len(overlap) * 3
        fh_score += min(4, len(fh_list))
    else:
        # 兼容旧数据
        fh = profile.family_history or {}
        pos = sum(1 for v in fh.values() if v)
        fh_score = min(10, pos * 4)
    fh_score = min(10, fh_score)
    dimensions.append({"name": "家族史", "max": 10, "score": fh_score,
                        "detail": f"{len(fh_list)} 条家族史记录" if fh_list else "旧数据兼容"})
    total += fh_score

    # 等级
    if total < 30:
        level = "low"
        level_label = "低危"
    elif total < 50:
        level = "medium"
        level_label = "中危"
    elif total < 70:
        level = "high"
        level_label = "高危"
    else:
        level = "critical"
        level_label = "极高危"

    return {
        "data": {
            "user_id": user_id,
            "total_score": total,
            "risk_level": level,
            "risk_level_label": level_label,
            "dimensions": dimensions,
        }
    }
