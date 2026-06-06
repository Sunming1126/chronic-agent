"""慢病建档模型 — 参照《国家基本公共卫生服务规范》"""

from sqlalchemy import (
    Column, Integer, String, Date, DateTime, Text, Float,
    ForeignKey, JSON, Boolean,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.base import Base


# ───────────────────── 主表 ─────────────────────

class PatientProfile(Base):
    """患者慢病档案（主表）"""
    __tablename__ = "patient_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    # --- 旧字段（保留兼容） ---
    diseases = Column(JSON)           # ["hypertension","diabetes","chd","copd"]
    family_history = Column(JSON)     # 旧格式 {"hypertension":true} — 新流程用子表
    risk_factors = Column(JSON)       # 旧格式 {"smoking":true} — 新流程用子表
    allergy_history = Column(String(500))
    medical_history = Column(Text)
    diagnosis_date = Column(Date)
    managing_doctor = Column(String(100))
    risk_level = Column(String(20), default="medium")
    baseline_data = Column(JSON)

    # --- 患者身份补充 ---
    id_card_no = Column(String(18))
    birth_date = Column(Date)
    ethnicity = Column(String(30))              # 民族
    education_level = Column(String(30))        # 文化程度
    occupation = Column(String(50))             # 职业
    marital_status = Column(String(20))         # 婚姻状况
    insurance_type = Column(String(30))         # 医保类型
    home_address = Column(String(300))
    emergency_contact = Column(String(50))
    emergency_contact_phone = Column(String(20))

    # --- 诊断详情 ---
    diabetes_type = Column(String(20))          # type1/type2/gestational/other
    hypertension_grade = Column(String(10))     # 1/2/3
    diagnosis_hospital = Column(String(100))
    initial_indicators = Column(JSON)           # {"fpg":7.2,"hba1c":8.1,"sbp":160}

    # --- 体格检查基线 ---
    weight = Column(Float)                      # kg
    bmi = Column(Float)
    waist_circumference = Column(Float)         # cm
    hip_circumference = Column(Float)           # cm
    baseline_sbp = Column(Integer)              # mmHg
    baseline_dbp = Column(Integer)
    baseline_heart_rate = Column(Integer)       # bpm
    heart_rhythm = Column(String(20))           # regular/irregular

    # --- 建档来源 ---
    source_encounter_id = Column(Integer, ForeignKey("encounters.id"), nullable=True)  # 触发建档的就诊记录

    # --- 管理信息 ---
    profile_no = Column(String(30), unique=True)  # CDC-YYYYMMDD-XXXXX
    managing_institution = Column(String(100))
    management_level = Column(String(20))       # low/medium/high/critical
    enrollment_date = Column(Date)
    next_followup_date = Column(Date)
    control_targets = Column(JSON)              # {"sbp":140,"dbp":90,"fpg":7,"hba1c":7}

    # --- 建档进度 ---
    completed_steps = Column(JSON, default=[])  # [1,2,3,5]

    # --- 时间戳 ---
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # --- 关联子表 ---
    lifestyle = relationship("PatientLifestyle", uselist=False, back_populates="profile",
                             cascade="all, delete-orphan")
    medical_histories = relationship("PatientMedicalHistory", back_populates="profile",
                                     cascade="all, delete-orphan")
    family_histories = relationship("PatientFamilyHistory", back_populates="profile",
                                    cascade="all, delete-orphan")
    allergies = relationship("PatientAllergy", back_populates="profile",
                             cascade="all, delete-orphan")
    lab_baseline = relationship("PatientLabBaseline", uselist=False, back_populates="profile",
                                cascade="all, delete-orphan")

    def __repr__(self):
        return f"<PatientProfile(user_id={self.user_id}, risk_level={self.risk_level})>"


# ───────────────────── 子表 ─────────────────────

class PatientLifestyle(Base):
    """生活方式评估 — 1:1"""
    __tablename__ = "patient_lifestyles"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("patient_profiles.id"), unique=True, nullable=False)

    # 吸烟
    smoking_status = Column(String(20))         # never/current/quit
    smoking_daily = Column(Integer)             # 支/天
    smoking_years = Column(Integer)
    quit_date = Column(Date)

    # 饮酒
    drinking_status = Column(String(20))        # never/occasional/regular/quit
    alcohol_type = Column(String(50))           # beer/wine/liquor/mixed
    drinking_amount = Column(String(50))        # 自由描述, e.g. "每天2两白酒"

    # 运动
    exercise_frequency = Column(String(30))     # none/1-2/3-4/5+
    exercise_duration = Column(Integer)         # 分钟/次
    exercise_type = Column(String(100))         # 散步/跑步/游泳…

    # 饮食
    diet_taste = Column(String(30))             # light/salty/sweet/oily/mixed
    salt_intake = Column(String(20))            # low/medium/high
    staple_food = Column(String(30))            # rice/noodle/mixed

    # 睡眠
    sleep_quality = Column(String(20))          # good/fair/poor
    sleep_hours = Column(Float)

    # 精神状态
    mental_status = Column(String(20))          # good/fair/poor/anxious/depressed

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    profile = relationship("PatientProfile", back_populates="lifestyle")


class PatientMedicalHistory(Base):
    """既往病史/手术外伤史 — 1:N"""
    __tablename__ = "patient_medical_histories"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=False)

    history_type = Column(String(20))           # disease/surgery/trauma
    disease_name = Column(String(100))
    diagnosis_year = Column(Integer)
    treatment = Column(String(300))
    is_current = Column(Boolean, default=True)  # 目前仍在患/已愈

    created_at = Column(DateTime, default=func.now())

    profile = relationship("PatientProfile", back_populates="medical_histories")


class PatientFamilyHistory(Base):
    """家族史 — 1:N"""
    __tablename__ = "patient_family_histories"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=False)

    relationship_type = Column(String(20))      # father/mother/sibling/grandparent
    disease_name = Column(String(100))          # hypertension/diabetes/chd/stroke/cancer
    note = Column(String(200))

    created_at = Column(DateTime, default=func.now())

    profile = relationship("PatientProfile", back_populates="family_histories")


class PatientAllergy(Base):
    """药物/食物过敏记录 — 1:N"""
    __tablename__ = "patient_allergies"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=False)

    allergen_type = Column(String(20))          # drug/food/other
    allergen_name = Column(String(100))
    reaction = Column(String(200))              # 过敏反应描述
    severity = Column(String(20))               # mild/moderate/severe

    created_at = Column(DateTime, default=func.now())

    profile = relationship("PatientProfile", back_populates="allergies")


class PatientLabBaseline(Base):
    """辅助检查基线 — 1:1"""
    __tablename__ = "patient_lab_baselines"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("patient_profiles.id"), unique=True, nullable=False)

    # 血常规
    hemoglobin = Column(Float)          # g/L
    wbc = Column(Float)                 # 10^9/L
    platelet = Column(Float)            # 10^9/L

    # 血糖
    fpg = Column(Float)                 # 空腹血糖 mmol/L
    ppg = Column(Float)                 # 餐后2h血糖 mmol/L
    hba1c = Column(Float)              # 糖化血红蛋白 %

    # 血脂
    tc = Column(Float)                  # 总胆固醇 mmol/L
    tg = Column(Float)                  # 甘油三酯 mmol/L
    ldl_c = Column(Float)              # 低密度脂蛋白 mmol/L
    hdl_c = Column(Float)              # 高密度脂蛋白 mmol/L

    # 肾功能
    creatinine = Column(Float)          # μmol/L
    bun = Column(Float)                 # mmol/L
    egfr = Column(Float)               # mL/min/1.73m²
    uric_acid = Column(Float)          # μmol/L

    # 尿常规
    urine_protein = Column(String(10))  # -/+/++/+++
    urine_glucose = Column(String(10))
    urine_ketone = Column(String(10))
    uacr = Column(Float)               # mg/g

    # 特殊检查
    ecg = Column(String(20))           # normal/abnormal
    ecg_note = Column(String(200))
    chest_xray = Column(String(20))
    chest_xray_note = Column(String(200))
    fundoscopy = Column(String(20))    # normal/abnormal/not_done
    fundoscopy_note = Column(String(200))
    foot_exam = Column(String(20))     # normal/abnormal/not_done
    foot_exam_note = Column(String(200))

    exam_date = Column(Date)

    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    profile = relationship("PatientProfile", back_populates="lab_baseline")
