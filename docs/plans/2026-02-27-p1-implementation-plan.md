# P1: 全模块骨架实施计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在慢病管理AI系统中实现6个新模块的核心骨架（慢病建档、智能预警、设备对接、随访管理、三师共管、效果评估），每个模块包含模型、API、前端页面。

**Architecture:** 新增8个SQLAlchemy模型、6个FastAPI路由模块、6个Vue页面。所有模型通过`init_db()`自动建表。前端增加角色切换器控制侧边栏菜单可见性。预警引擎作为公共函数嵌入健康数据写入流程。

**Tech Stack:** Python FastAPI + SQLAlchemy ORM + MySQL, Vue 3 + Element Plus + ECharts + TypeScript, Vite

**Project Root:** `/d/users/kevin/fusiontech/project/agent/`

---

## Task 1: 慢病建档 - PatientProfile 模型

**Files:**
- Create: `backend/app/models/patient_profile.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/patient_profile.py
"""慢病建档模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class PatientProfile(Base):
    """患者档案"""
    __tablename__ = "patient_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    diseases = Column(JSON)  # ["hypertension","diabetes","chd","copd"]
    family_history = Column(JSON)  # {"hypertension":true,"diabetes":false}
    risk_factors = Column(JSON)  # {"smoking":true,"drinking":false,"sedentary":true}
    allergy_history = Column(String(500))
    medical_history = Column(Text)
    diagnosis_date = Column(Date)
    managing_doctor = Column(String(100))
    risk_level = Column(String(20), default="medium")  # low/medium/high/critical
    baseline_data = Column(JSON)  # 建档时基线指标快照
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<PatientProfile(user_id={self.user_id}, diseases={self.diseases})>"
```

**Step 2: Register in models/__init__.py**

Add to `backend/app/models/__init__.py`:
```python
from .patient_profile import PatientProfile
```
Add `"PatientProfile"` to `__all__`.

**Step 3: Register in database/base.py init_db()**

Add `PatientProfile` to the import list inside `init_db()`.

**Step 4: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.patient_profile import PatientProfile; print('OK')"`
Expected: `OK`

**Step 5: Commit**

```bash
git add backend/app/models/patient_profile.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add PatientProfile model for chronic disease registration"
```

---

## Task 2: 智能预警 - Alert + AlertRule 模型

**Files:**
- Create: `backend/app/models/alert.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/alert.py
"""智能预警模型"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class Alert(Base):
    """预警记录"""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    alert_type = Column(String(30), nullable=False)  # blood_glucose_high/low, blood_pressure_high, follow_up_due, custom
    severity = Column(String(20), nullable=False)  # warning/critical/emergency
    title = Column(String(200), nullable=False)
    message = Column(Text)
    trigger_value = Column(String(100))  # e.g. "18.5 mmol/L"
    threshold = Column(String(100))  # e.g. ">16.7 mmol/L"
    source_data_id = Column(Integer)  # 关联的健康数据ID
    is_read = Column(Boolean, default=False)
    is_handled = Column(Boolean, default=False)
    handled_by = Column(String(100))
    handled_note = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Alert(type={self.alert_type}, severity={self.severity})>"


class AlertRule(Base):
    """预警规则"""
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # NULL=全局规则
    metric_type = Column(String(30), nullable=False)  # blood_glucose/blood_pressure/heart_rate/weight
    condition = Column(String(20), nullable=False)  # gt/lt/gte/lte
    threshold_value = Column(Float, nullable=False)
    severity = Column(String(20), nullable=False, default="warning")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<AlertRule(metric={self.metric_type}, {self.condition} {self.threshold_value})>"
```

**Step 2: Register in models/__init__.py and database/base.py**

Add `Alert, AlertRule` imports and `__all__` entries. Add to `init_db()`.

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.alert import Alert, AlertRule; print('OK')"`
Expected: `OK`

**Step 4: Commit**

```bash
git add backend/app/models/alert.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add Alert and AlertRule models for smart alert system"
```

---

## Task 3: 设备对接 - Device 模型

**Files:**
- Create: `backend/app/models/device.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/device.py
"""设备管理模型"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from ..database.base import Base


class Device(Base):
    """监测设备"""
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    device_type = Column(String(30), nullable=False)  # glucometer/bp_monitor/weight_scale/fitness_band
    device_name = Column(String(100), nullable=False)
    device_sn = Column(String(100), unique=True, nullable=False)  # 设备序列号
    brand = Column(String(50))
    status = Column(String(20), default="bound")  # bound/unbound/offline
    last_sync_at = Column(DateTime)
    bind_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<Device(name={self.device_name}, sn={self.device_sn})>"
```

**Step 2: Register in models/__init__.py and database/base.py**

Add `Device` import, `__all__` entry, and `init_db()` import.

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.device import Device; print('OK')"`
Expected: `OK`

**Step 4: Commit**

```bash
git add backend/app/models/device.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add Device model for monitoring device integration"
```

---

## Task 4: 随访管理 - FollowUpPlan + FollowUpRecord 模型

**Files:**
- Create: `backend/app/models/follow_up.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/follow_up.py
"""随访管理模型"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class FollowUpPlan(Base):
    """随访计划"""
    __tablename__ = "follow_up_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan_name = Column(String(200), nullable=False)
    disease_type = Column(String(50), nullable=False)  # hypertension/diabetes/chd/copd
    frequency = Column(String(30), default="quarterly")  # monthly/quarterly/semi_annual
    risk_level = Column(String(20))
    next_follow_date = Column(Date)
    total_visits = Column(Integer, default=0)  # 0=持续
    completed_visits = Column(Integer, default=0)
    status = Column(String(20), default="active")  # active/paused/completed
    template = Column(JSON)  # 随访检查项目模板
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<FollowUpPlan(name={self.plan_name}, disease={self.disease_type})>"


class FollowUpRecord(Base):
    """随访记录"""
    __tablename__ = "follow_up_records"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("follow_up_plans.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    visit_date = Column(DateTime, nullable=False)
    visit_type = Column(String(20), default="scheduled")  # scheduled/unscheduled
    visitor = Column(String(100))  # 随访人
    vital_signs = Column(JSON)  # {"bp":"130/85","glucose":6.5,"weight":72,"heart_rate":78}
    symptoms = Column(JSON)  # ["头晕","乏力"]
    lifestyle = Column(JSON)  # {"smoking":false,"exercise_freq":"3次/周","diet_compliance":"良好"}
    medication_review = Column(JSON)  # {"adherence":"good","side_effects":"无"}
    exam_results = Column(JSON)  # {"HbA1c":6.8}
    assessment = Column(String(20))  # improved/stable/worsened/critical
    ai_suggestion = Column(Text)
    next_follow_date = Column(Date)
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<FollowUpRecord(plan_id={self.plan_id}, date={self.visit_date})>"
```

**Step 2: Register in models/__init__.py and database/base.py**

Add `FollowUpPlan, FollowUpRecord` imports, `__all__` entries, and `init_db()` imports.

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.follow_up import FollowUpPlan, FollowUpRecord; print('OK')"`
Expected: `OK`

**Step 4: Commit**

```bash
git add backend/app/models/follow_up.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add FollowUpPlan and FollowUpRecord models"
```

---

## Task 5: 三师共管 - InterventionPlan + HealthEducation 模型

**Files:**
- Create: `backend/app/models/intervention.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/intervention.py
"""三师共管模型 - 干预方案与健康教育"""

from sqlalchemy import Column, Integer, String, Date, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class InterventionPlan(Base):
    """干预方案"""
    __tablename__ = "intervention_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(30), nullable=False)  # doctor/nutritionist/health_manager
    creator_name = Column(String(100))
    plan_type = Column(String(30), nullable=False)  # medication/diet/exercise/comprehensive
    title = Column(String(200), nullable=False)
    content = Column(JSON)  # 方案详情
    ai_generated = Column(Boolean, default=False)
    status = Column(String(20), default="draft")  # draft/active/completed/cancelled
    start_date = Column(Date)
    end_date = Column(Date)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<InterventionPlan(title={self.title}, role={self.role})>"


class HealthEducation(Base):
    """健康教育"""
    __tablename__ = "health_educations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(30))  # medication/diet/exercise/disease/lifestyle
    pushed_by = Column(String(30))  # doctor/nutritionist/health_manager/system
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<HealthEducation(title={self.title})>"
```

**Step 2: Register in models/__init__.py and database/base.py**

Add `InterventionPlan, HealthEducation` imports, `__all__` entries, and `init_db()` imports.

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.intervention import InterventionPlan, HealthEducation; print('OK')"`
Expected: `OK`

**Step 4: Commit**

```bash
git add backend/app/models/intervention.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add InterventionPlan and HealthEducation models"
```

---

## Task 6: 效果评估 - ControlRateRecord + Complication 模型

**Files:**
- Create: `backend/app/models/evaluation.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/database/base.py`

**Step 1: Create the model file**

```python
# backend/app/models/evaluation.py
"""效果评估模型"""

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func

from ..database.base import Base


class ControlRateRecord(Base):
    """控制率记录"""
    __tablename__ = "control_rate_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    period_type = Column(String(20), nullable=False)  # monthly/quarterly/annual
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    glucose_control = Column(JSON)  # {total_readings, in_target, rate, target}
    bp_control = Column(JSON)  # {total_readings, in_target, rate, target}
    hba1c_estimate = Column(Float)
    weight_change = Column(Float)
    medication_adherence = Column(Float)
    exercise_compliance = Column(Float)
    overall_score = Column(Float)  # 0-100
    trend = Column(String(20))  # improving/stable/worsening
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ControlRateRecord(user={self.user_id}, period={self.period_type}, score={self.overall_score})>"


class Complication(Base):
    """并发症记录"""
    __tablename__ = "complications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    complication_type = Column(String(50), nullable=False)  # diabetic_retinopathy/nephropathy/coronary/stroke/peripheral_neuropathy/other
    name = Column(String(200), nullable=False)
    diagnosed_date = Column(Date)
    severity = Column(String(20))  # mild/moderate/severe
    status = Column(String(20), default="active")  # active/managed/resolved
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Complication(name={self.name}, severity={self.severity})>"
```

**Step 2: Register in models/__init__.py and database/base.py**

Add `ControlRateRecord, Complication` imports, `__all__` entries, and `init_db()` imports.

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.models.evaluation import ControlRateRecord, Complication; print('OK')"`
Expected: `OK`

**Step 4: Commit**

```bash
git add backend/app/models/evaluation.py backend/app/models/__init__.py backend/app/database/base.py
git commit -m "feat: add ControlRateRecord and Complication models for outcome evaluation"
```

---

## Task 7: 预警引擎公共函数

**Files:**
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/alert_engine.py`

**Step 1: Create services package and alert engine**

```python
# backend/app/services/__init__.py
from .alert_engine import check_and_create_alerts

__all__ = ["check_and_create_alerts"]
```

```python
# backend/app/services/alert_engine.py
"""预警引擎 - 健康数据写入后自动检查是否触发预警"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List, Dict
from datetime import datetime

from ..models.alert import Alert, AlertRule


# 默认预警规则（当数据库无规则时使用）
DEFAULT_RULES = [
    {"metric_type": "blood_glucose", "condition": "gt", "threshold_value": 16.7, "severity": "emergency"},
    {"metric_type": "blood_glucose", "condition": "lt", "threshold_value": 3.0, "severity": "emergency"},
    {"metric_type": "blood_glucose", "condition": "gt", "threshold_value": 10.0, "severity": "warning"},
    {"metric_type": "blood_pressure_systolic", "condition": "gt", "threshold_value": 180, "severity": "emergency"},
    {"metric_type": "blood_pressure_systolic", "condition": "gt", "threshold_value": 140, "severity": "warning"},
]

# 预警标题和消息模板
ALERT_TEMPLATES = {
    ("blood_glucose", "gt", "emergency"): {
        "type": "blood_glucose_high",
        "title": "血糖严重偏高",
        "message": "血糖值{value} mmol/L，超过危急值{threshold} mmol/L，请立即就医！",
    },
    ("blood_glucose", "lt", "emergency"): {
        "type": "blood_glucose_low",
        "title": "低血糖危急",
        "message": "血糖值{value} mmol/L，低于危急值{threshold} mmol/L，请立即补充糖分并就医！",
    },
    ("blood_glucose", "gt", "warning"): {
        "type": "blood_glucose_high",
        "title": "血糖偏高预警",
        "message": "血糖值{value} mmol/L，超过预警值{threshold} mmol/L，请注意饮食控制。",
    },
    ("blood_pressure_systolic", "gt", "emergency"): {
        "type": "blood_pressure_high",
        "title": "血压严重偏高",
        "message": "收缩压{value} mmHg，超过危急值{threshold} mmHg，请立即就医！",
    },
    ("blood_pressure_systolic", "gt", "warning"): {
        "type": "blood_pressure_high",
        "title": "血压偏高预警",
        "message": "收缩压{value} mmHg，超过预警值{threshold} mmHg，请注意休息和用药。",
    },
}


def _match_condition(value: float, condition: str, threshold: float) -> bool:
    """检查值是否匹配条件"""
    if condition == "gt":
        return value > threshold
    elif condition == "lt":
        return value < threshold
    elif condition == "gte":
        return value >= threshold
    elif condition == "lte":
        return value <= threshold
    return False


def _get_rules(db: Session, user_id: int, metric_type: str) -> List[Dict]:
    """获取适用的预警规则（用户级 > 全局级 > 默认）"""
    rules = db.query(AlertRule).filter(
        and_(
            AlertRule.metric_type == metric_type,
            AlertRule.is_active == True,
            (AlertRule.user_id == user_id) | (AlertRule.user_id == None)
        )
    ).all()

    if rules:
        return [{"metric_type": r.metric_type, "condition": r.condition,
                 "threshold_value": r.threshold_value, "severity": r.severity} for r in rules]

    # 没有数据库规则时用默认
    return [r for r in DEFAULT_RULES if r["metric_type"] == metric_type]


def check_and_create_alerts(
    db: Session,
    user_id: int,
    metric_type: str,
    value: float,
    source_data_id: Optional[int] = None
) -> List[Alert]:
    """
    检查健康数据是否触发预警，如果命中则创建Alert记录。

    参数:
    - metric_type: blood_glucose / blood_pressure_systolic
    - value: 实测值
    - source_data_id: 关联的健康数据记录ID

    返回: 创建的Alert列表（可能0到多个）
    """
    rules = _get_rules(db, user_id, metric_type)
    created_alerts = []

    for rule in rules:
        if _match_condition(value, rule["condition"], rule["threshold_value"]):
            # 查找模板
            template_key = (rule["metric_type"], rule["condition"], rule["severity"])
            template = ALERT_TEMPLATES.get(template_key, {
                "type": f"{metric_type}_abnormal",
                "title": f"{metric_type}异常",
                "message": f"值{value}触发了{rule['condition']} {rule['threshold_value']}的规则",
            })

            alert = Alert(
                user_id=user_id,
                alert_type=template["type"],
                severity=rule["severity"],
                title=template["title"],
                message=template["message"].format(value=value, threshold=rule["threshold_value"]),
                trigger_value=str(value),
                threshold=f"{rule['condition']} {rule['threshold_value']}",
                source_data_id=source_data_id,
            )
            db.add(alert)
            created_alerts.append(alert)

    if created_alerts:
        db.commit()

    return created_alerts
```

**Step 2: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.services.alert_engine import check_and_create_alerts; print('OK')"`
Expected: `OK`

**Step 3: Commit**

```bash
git add backend/app/services/
git commit -m "feat: add alert engine for auto health data screening"
```

---

## Task 8: 慢病建档 API

**Files:**
- Create: `backend/app/api/patient.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`

**Step 1: Create the API file**

```python
# backend/app/api/patient.py
"""慢病建档API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date

from ..database.base import get_db
from ..models.patient_profile import PatientProfile
from ..models import User

router = APIRouter(prefix="/api/patient", tags=["慢病建档"])


class PatientProfileCreate(BaseModel):
    user_id: int
    diseases: List[str] = []
    family_history: Optional[dict] = None
    risk_factors: Optional[dict] = None
    allergy_history: Optional[str] = None
    medical_history: Optional[str] = None
    diagnosis_date: Optional[date] = None
    managing_doctor: Optional[str] = None
    baseline_data: Optional[dict] = None


@router.post("/profile")
def create_or_update_profile(data: PatientProfileCreate, db: Session = Depends(get_db)):
    """创建或更新患者档案"""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == data.user_id).first()

    if profile:
        for key, value in data.model_dump(exclude_unset=True).items():
            if key != "user_id":
                setattr(profile, key, value)
    else:
        profile = PatientProfile(**data.model_dump())
        db.add(profile)

    # 自动计算风险等级
    profile.risk_level = _calculate_risk_level(data.diseases, data.family_history, data.risk_factors)

    db.commit()
    db.refresh(profile)
    return {"success": True, "data": _profile_to_dict(profile)}


@router.get("/profile/{user_id}")
def get_profile(user_id: int, db: Session = Depends(get_db)):
    """获取患者档案"""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if not profile:
        return {"data": None, "message": "暂无建档信息"}

    # 合并用户基本信息
    user = db.query(User).filter(User.id == user_id).first()
    result = _profile_to_dict(profile)
    if user:
        result["user_info"] = {
            "name": user.name,
            "age": user.age,
            "gender": user.gender,
            "height": user.height,
        }
    return {"data": result}


@router.get("/risk-factors/{user_id}")
def assess_risk_factors(user_id: int, db: Session = Depends(get_db)):
    """危险因素评估"""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="请先完成建档")

    risk_factors = profile.risk_factors or {}
    family_history = profile.family_history or {}
    diseases = profile.diseases or []

    score = 0
    details = []

    # 病种数量
    if len(diseases) >= 3:
        score += 30
        details.append({"factor": "多病种共存", "impact": "high", "desc": f"同时患有{len(diseases)}种慢性病"})
    elif len(diseases) >= 2:
        score += 20
        details.append({"factor": "多病种共存", "impact": "medium", "desc": f"同时患有{len(diseases)}种慢性病"})

    # 家族史
    family_count = sum(1 for v in family_history.values() if v)
    if family_count >= 2:
        score += 20
        details.append({"factor": "家族史", "impact": "high", "desc": f"{family_count}项阳性家族史"})
    elif family_count >= 1:
        score += 10
        details.append({"factor": "家族史", "impact": "medium", "desc": f"{family_count}项阳性家族史"})

    # 生活方式
    if risk_factors.get("smoking"):
        score += 15
        details.append({"factor": "吸烟", "impact": "high", "desc": "吸烟显著增加心血管风险"})
    if risk_factors.get("drinking"):
        score += 10
        details.append({"factor": "饮酒", "impact": "medium", "desc": "过量饮酒影响血压和血糖"})
    if risk_factors.get("sedentary"):
        score += 10
        details.append({"factor": "久坐", "impact": "medium", "desc": "缺乏运动不利于慢病控制"})
    if risk_factors.get("high_salt"):
        score += 10
        details.append({"factor": "高盐饮食", "impact": "medium", "desc": "高盐饮食增加高血压风险"})
    if risk_factors.get("obesity"):
        score += 15
        details.append({"factor": "肥胖", "impact": "high", "desc": "BMI超标增加多种慢病风险"})

    risk_level = "low" if score < 30 else "medium" if score < 60 else "high" if score < 80 else "critical"

    return {
        "data": {
            "total_score": min(score, 100),
            "risk_level": risk_level,
            "details": details,
            "suggestion": _get_risk_suggestion(risk_level),
        }
    }


def _calculate_risk_level(diseases, family_history, risk_factors):
    """根据病种、家族史、危险因素计算风险等级"""
    score = 0
    score += len(diseases or []) * 10
    score += sum(1 for v in (family_history or {}).values() if v) * 8
    score += sum(1 for v in (risk_factors or {}).values() if v) * 6
    if score < 20:
        return "low"
    elif score < 40:
        return "medium"
    elif score < 60:
        return "high"
    return "critical"


def _get_risk_suggestion(level):
    suggestions = {
        "low": "您的危险因素较少，请继续保持良好的生活习惯，定期监测。",
        "medium": "您存在一定的危险因素，建议加强健康管理，定期随访。",
        "high": "您的危险因素较多，建议尽快咨询医生，制定个性化管理方案。",
        "critical": "您的危险因素很高，请立即咨询主治医生，进行全面的健康评估和干预。",
    }
    return suggestions.get(level, "")


def _profile_to_dict(p: PatientProfile) -> dict:
    return {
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
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
    }
```

**Step 2: Register router**

In `backend/app/api/__init__.py` add:
```python
from .patient import router as patient_router
```
Add `"patient_router"` to `__all__`.

In `backend/app/main.py` add:
```python
from .api import (..., patient_router)
app.include_router(patient_router)
```

**Step 3: Verify**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && python -c "from app.api.patient import router; print('routes:', len(router.routes))"`
Expected: `routes: 3`

**Step 4: Commit**

```bash
git add backend/app/api/patient.py backend/app/api/__init__.py backend/app/main.py
git commit -m "feat: add patient profile API for chronic disease registration"
```

---

## Task 9: 智能预警 API

**Files:**
- Create: `backend/app/api/alert.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/api/health.py` (注入预警检查)

**Step 1: Create alert API**

```python
# backend/app/api/alert.py
"""智能预警API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.alert import Alert, AlertRule

router = APIRouter(prefix="/api/alert", tags=["智能预警"])


class AlertRuleCreate(BaseModel):
    user_id: Optional[int] = None
    metric_type: str
    condition: str
    threshold_value: float
    severity: str = "warning"


class AlertHandleRequest(BaseModel):
    handled_by: str
    handled_note: Optional[str] = None


@router.get("/{user_id}")
def get_alerts(user_id: int, severity: Optional[str] = None, is_read: Optional[bool] = None,
               limit: int = 50, db: Session = Depends(get_db)):
    """获取预警列表"""
    query = db.query(Alert).filter(Alert.user_id == user_id)
    if severity:
        query = query.filter(Alert.severity == severity)
    if is_read is not None:
        query = query.filter(Alert.is_read == is_read)
    alerts = query.order_by(desc(Alert.created_at)).limit(limit).all()
    return {"data": [_alert_to_dict(a) for a in alerts]}


@router.get("/unread-count/{user_id}")
def get_unread_count(user_id: int, db: Session = Depends(get_db)):
    """获取未读预警数量"""
    count = db.query(Alert).filter(
        and_(Alert.user_id == user_id, Alert.is_read == False)
    ).count()
    return {"data": {"count": count}}


@router.put("/{alert_id}/read")
def mark_read(alert_id: int, db: Session = Depends(get_db)):
    """标记预警已读"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="预警不存在")
    alert.is_read = True
    db.commit()
    return {"success": True}


@router.put("/{alert_id}/handle")
def handle_alert(alert_id: int, data: AlertHandleRequest, db: Session = Depends(get_db)):
    """处理预警"""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="预警不存在")
    alert.is_handled = True
    alert.is_read = True
    alert.handled_by = data.handled_by
    alert.handled_note = data.handled_note
    db.commit()
    return {"success": True}


@router.get("/rules/{user_id}")
def get_rules(user_id: int, db: Session = Depends(get_db)):
    """获取预警规则"""
    rules = db.query(AlertRule).filter(
        (AlertRule.user_id == user_id) | (AlertRule.user_id == None)
    ).filter(AlertRule.is_active == True).all()
    return {"data": [_rule_to_dict(r) for r in rules]}


@router.post("/rules")
def create_rule(data: AlertRuleCreate, db: Session = Depends(get_db)):
    """创建预警规则"""
    rule = AlertRule(**data.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return {"success": True, "data": _rule_to_dict(rule)}


def _alert_to_dict(a: Alert) -> dict:
    return {
        "id": a.id, "user_id": a.user_id, "alert_type": a.alert_type,
        "severity": a.severity, "title": a.title, "message": a.message,
        "trigger_value": a.trigger_value, "threshold": a.threshold,
        "is_read": a.is_read, "is_handled": a.is_handled,
        "handled_by": a.handled_by, "handled_note": a.handled_note,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
    }


def _rule_to_dict(r: AlertRule) -> dict:
    return {
        "id": r.id, "user_id": r.user_id, "metric_type": r.metric_type,
        "condition": r.condition, "threshold_value": r.threshold_value,
        "severity": r.severity, "is_active": r.is_active,
    }
```

**Step 2: Inject alert check into health.py**

In `backend/app/api/health.py`, after each `db.commit()` + `db.refresh(record)` in `create_blood_glucose` and `create_blood_pressure`:

For blood glucose (after line 58 `db.refresh(record)`):
```python
        # 预警检查
        from ..services.alert_engine import check_and_create_alerts
        check_and_create_alerts(db, data.user_id, "blood_glucose", data.value, record.id)
```

For blood pressure (after line 79 `db.refresh(record)`):
```python
        # 预警检查
        from ..services.alert_engine import check_and_create_alerts
        check_and_create_alerts(db, data.user_id, "blood_pressure_systolic", data.systolic, record.id)
```

**Step 3: Register router in __init__.py and main.py**

Add `alert_router` following the existing pattern.

**Step 4: Commit**

```bash
git add backend/app/api/alert.py backend/app/api/__init__.py backend/app/main.py backend/app/api/health.py
git commit -m "feat: add alert API and integrate alert engine into health data endpoints"
```

---

## Task 10: 设备对接 API + 模拟脚本

**Files:**
- Create: `backend/app/api/device.py`
- Create: `scripts/simulate_device.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`

**Step 1: Create device API**

```python
# backend/app/api/device.py
"""设备管理API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from ..database.base import get_db
from ..models.device import Device
from ..models import BloodGlucose, BloodPressure, Weight
from ..models.health_data import MeasurementType
from ..services.alert_engine import check_and_create_alerts

router = APIRouter(prefix="/api/device", tags=["设备管理"])


class DeviceBindRequest(BaseModel):
    user_id: int
    device_type: str  # glucometer/bp_monitor/weight_scale/fitness_band
    device_name: str
    device_sn: str
    brand: Optional[str] = None


class DeviceDataUpload(BaseModel):
    device_sn: str
    data_type: str  # blood_glucose/blood_pressure/weight
    readings: List[dict]  # [{"value":6.8,"measured_at":"...","extra":{}}]


@router.post("/bind")
def bind_device(data: DeviceBindRequest, db: Session = Depends(get_db)):
    """绑定设备"""
    existing = db.query(Device).filter(Device.device_sn == data.device_sn).first()
    if existing:
        if existing.status == "bound":
            raise HTTPException(status_code=400, detail="该设备已被绑定")
        existing.user_id = data.user_id
        existing.status = "bound"
        existing.bind_at = datetime.now()
        db.commit()
        db.refresh(existing)
        return {"success": True, "data": _device_to_dict(existing)}

    device = Device(**data.model_dump(), status="bound", bind_at=datetime.now())
    db.add(device)
    db.commit()
    db.refresh(device)
    return {"success": True, "data": _device_to_dict(device)}


@router.get("/{user_id}")
def get_devices(user_id: int, db: Session = Depends(get_db)):
    """获取用户设备列表"""
    devices = db.query(Device).filter(
        Device.user_id == user_id, Device.status == "bound"
    ).all()
    return {"data": [_device_to_dict(d) for d in devices]}


@router.delete("/{device_id}")
def unbind_device(device_id: int, db: Session = Depends(get_db)):
    """解绑设备"""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    device.status = "unbound"
    db.commit()
    return {"success": True, "message": f"已解绑设备：{device.device_name}"}


@router.post("/data")
def upload_device_data(data: DeviceDataUpload, db: Session = Depends(get_db)):
    """设备数据上传接口"""
    device = db.query(Device).filter(
        Device.device_sn == data.device_sn, Device.status == "bound"
    ).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备未绑定或不存在")

    user_id = device.user_id
    created_ids = []

    for reading in data.readings:
        measured_at = datetime.fromisoformat(reading["measured_at"]) if "measured_at" in reading else datetime.now()
        extra = reading.get("extra", {})

        if data.data_type == "blood_glucose":
            record = BloodGlucose(
                user_id=user_id,
                value=reading["value"],
                measurement_type=MeasurementType(extra.get("type", "random")),
                measured_at=measured_at,
                notes=f"设备上传: {device.device_name}"
            )
            db.add(record)
            db.flush()
            check_and_create_alerts(db, user_id, "blood_glucose", reading["value"], record.id)
            created_ids.append(record.id)

        elif data.data_type == "blood_pressure":
            record = BloodPressure(
                user_id=user_id,
                systolic=reading["systolic"],
                diastolic=reading["diastolic"],
                heart_rate=reading.get("heart_rate"),
                measured_at=measured_at,
                notes=f"设备上传: {device.device_name}"
            )
            db.add(record)
            db.flush()
            check_and_create_alerts(db, user_id, "blood_pressure_systolic", reading["systolic"], record.id)
            created_ids.append(record.id)

        elif data.data_type == "weight":
            record = Weight(
                user_id=user_id,
                value=reading["value"],
                bmi=reading.get("bmi"),
                measured_at=measured_at,
                notes=f"设备上传: {device.device_name}"
            )
            db.add(record)
            db.flush()
            created_ids.append(record.id)

    device.last_sync_at = datetime.now()
    db.commit()

    return {"success": True, "message": f"已上传{len(created_ids)}条数据", "ids": created_ids}


def _device_to_dict(d: Device) -> dict:
    return {
        "id": d.id, "user_id": d.user_id, "device_type": d.device_type,
        "device_name": d.device_name, "device_sn": d.device_sn, "brand": d.brand,
        "status": d.status,
        "last_sync_at": d.last_sync_at.strftime("%Y-%m-%d %H:%M:%S") if d.last_sync_at else None,
        "bind_at": d.bind_at.strftime("%Y-%m-%d %H:%M:%S") if d.bind_at else None,
    }
```

**Step 2: Create simulate_device.py**

```python
# scripts/simulate_device.py
"""模拟设备数据上传脚本"""

import requests
import random
from datetime import datetime, timedelta
import argparse

BASE_URL = "http://127.0.0.1:8000/api"


def simulate_glucometer(device_sn: str, days: int = 7):
    """模拟血糖仪上报"""
    readings = []
    for d in range(days, 0, -1):
        date = datetime.now() - timedelta(days=d)
        # 空腹
        readings.append({
            "value": round(random.uniform(4.5, 8.5), 1),
            "measured_at": date.replace(hour=7, minute=0).isoformat(),
            "extra": {"type": "fasting"}
        })
        # 餐后
        readings.append({
            "value": round(random.uniform(6.0, 12.0), 1),
            "measured_at": date.replace(hour=10, minute=0).isoformat(),
            "extra": {"type": "after_meal"}
        })

    resp = requests.post(f"{BASE_URL}/device/data", json={
        "device_sn": device_sn, "data_type": "blood_glucose", "readings": readings
    })
    print(f"血糖仪: {resp.json()}")


def simulate_bp_monitor(device_sn: str, days: int = 7):
    """模拟血压计上报"""
    readings = []
    for d in range(days, 0, -1):
        date = datetime.now() - timedelta(days=d)
        for hour in [7, 20]:
            readings.append({
                "systolic": random.randint(115, 150),
                "diastolic": random.randint(70, 95),
                "heart_rate": random.randint(60, 90),
                "measured_at": date.replace(hour=hour, minute=0).isoformat(),
            })

    resp = requests.post(f"{BASE_URL}/device/data", json={
        "device_sn": device_sn, "data_type": "blood_pressure", "readings": readings
    })
    print(f"血压计: {resp.json()}")


def simulate_weight_scale(device_sn: str, days: int = 7):
    """模拟体重秤上报"""
    base_weight = 73.0
    readings = []
    for d in range(days, 0, -1):
        date = datetime.now() - timedelta(days=d)
        weight = round(base_weight + random.uniform(-0.5, 0.5), 1)
        readings.append({
            "value": weight,
            "measured_at": date.replace(hour=7, minute=30).isoformat(),
        })

    resp = requests.post(f"{BASE_URL}/device/data", json={
        "device_sn": device_sn, "data_type": "weight", "readings": readings
    })
    print(f"体重秤: {resp.json()}")


def bind_devices(user_id: int = 1):
    """绑定模拟设备"""
    devices = [
        {"user_id": user_id, "device_type": "glucometer", "device_name": "三诺血糖仪GA-6", "device_sn": "SN-GLU-001", "brand": "三诺"},
        {"user_id": user_id, "device_type": "bp_monitor", "device_name": "欧姆龙血压计HEM-7121", "device_sn": "SN-BP-001", "brand": "欧姆龙"},
        {"user_id": user_id, "device_type": "weight_scale", "device_name": "小米体重秤2", "device_sn": "SN-WS-001", "brand": "小米"},
    ]
    for d in devices:
        resp = requests.post(f"{BASE_URL}/device/bind", json=d)
        print(f"绑定 {d['device_name']}: {resp.json().get('success', resp.json())}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="模拟设备数据上传")
    parser.add_argument("--days", type=int, default=7, help="模拟天数")
    parser.add_argument("--bind", action="store_true", help="先绑定设备")
    args = parser.parse_args()

    if args.bind:
        bind_devices()

    simulate_glucometer("SN-GLU-001", args.days)
    simulate_bp_monitor("SN-BP-001", args.days)
    simulate_weight_scale("SN-WS-001", args.days)
    print("模拟完成！")
```

**Step 3: Register router in __init__.py and main.py**

Add `device_router` following existing pattern.

**Step 4: Commit**

```bash
git add backend/app/api/device.py scripts/simulate_device.py backend/app/api/__init__.py backend/app/main.py
git commit -m "feat: add device management API and simulation script"
```

---

## Task 11: 随访管理 API

**Files:**
- Create: `backend/app/api/follow_up.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`

**Step 1: Create follow-up API**

```python
# backend/app/api/follow_up.py
"""随访管理API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date, timedelta

from ..database.base import get_db
from ..models.follow_up import FollowUpPlan, FollowUpRecord

router = APIRouter(prefix="/api/follow-up", tags=["随访管理"])

# 随访模板
FOLLOW_UP_TEMPLATES = {
    "hypertension": {
        "name": "高血压随访计划",
        "frequency": "quarterly",
        "template": {
            "vital_signs": ["blood_pressure", "heart_rate", "weight", "bmi"],
            "symptoms": ["头晕", "头痛", "胸闷", "心悸", "视物模糊", "鼻出血"],
            "lifestyle": ["smoking", "drinking", "salt_intake", "exercise_freq"],
            "medication_items": ["adherence", "side_effects", "dose_adjustment"],
            "exam_items": ["血脂", "肾功能", "心电图", "眼底检查"],
        }
    },
    "diabetes": {
        "name": "糖尿病随访计划",
        "frequency": "quarterly",
        "template": {
            "vital_signs": ["blood_glucose", "blood_pressure", "weight", "bmi"],
            "symptoms": ["多饮", "多尿", "多食", "体重下降", "视物模糊", "手脚麻木"],
            "lifestyle": ["diet_compliance", "exercise_freq", "smoking"],
            "medication_items": ["adherence", "side_effects", "insulin_adjustment"],
            "exam_items": ["HbA1c", "血脂", "肾功能", "足部检查", "眼底检查"],
        }
    },
    "chd": {
        "name": "冠心病随访计划",
        "frequency": "monthly",
        "template": {
            "vital_signs": ["blood_pressure", "heart_rate", "weight"],
            "symptoms": ["胸痛", "胸闷", "气短", "心悸", "水肿"],
            "lifestyle": ["smoking", "drinking", "exercise_freq", "stress_level"],
            "medication_items": ["adherence", "side_effects", "anticoagulant"],
            "exam_items": ["心电图", "心脏超声", "血脂", "凝血功能"],
        }
    },
    "copd": {
        "name": "COPD随访计划",
        "frequency": "quarterly",
        "template": {
            "vital_signs": ["blood_pressure", "heart_rate", "spo2"],
            "symptoms": ["咳嗽", "咳痰", "气短", "喘息", "胸闷"],
            "lifestyle": ["smoking", "exercise_freq", "air_quality"],
            "medication_items": ["adherence", "inhaler_technique", "side_effects"],
            "exam_items": ["肺功能", "胸部CT", "血气分析"],
        }
    },
}

FREQUENCY_DAYS = {"monthly": 30, "quarterly": 90, "semi_annual": 180}


class FollowUpPlanCreate(BaseModel):
    user_id: int
    disease_type: str
    frequency: Optional[str] = None  # 不传则用模板默认
    risk_level: Optional[str] = None


class FollowUpRecordCreate(BaseModel):
    plan_id: int
    user_id: int
    visit_date: Optional[datetime] = None
    visit_type: str = "scheduled"
    visitor: Optional[str] = None
    vital_signs: Optional[dict] = None
    symptoms: Optional[list] = None
    lifestyle: Optional[dict] = None
    medication_review: Optional[dict] = None
    exam_results: Optional[dict] = None
    assessment: Optional[str] = None
    notes: Optional[str] = None


@router.get("/templates")
def get_templates():
    """获取随访模板"""
    return {"data": {k: {"name": v["name"], "frequency": v["frequency"], "template": v["template"]}
                     for k, v in FOLLOW_UP_TEMPLATES.items()}}


@router.post("/plan")
def create_plan(data: FollowUpPlanCreate, db: Session = Depends(get_db)):
    """创建随访计划"""
    tmpl = FOLLOW_UP_TEMPLATES.get(data.disease_type)
    if not tmpl:
        raise HTTPException(status_code=400, detail=f"不支持的病种: {data.disease_type}")

    freq = data.frequency or tmpl["frequency"]
    next_date = date.today() + timedelta(days=FREQUENCY_DAYS.get(freq, 90))

    plan = FollowUpPlan(
        user_id=data.user_id,
        plan_name=tmpl["name"],
        disease_type=data.disease_type,
        frequency=freq,
        risk_level=data.risk_level,
        next_follow_date=next_date,
        template=tmpl["template"],
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


@router.get("/plan/{user_id}")
def get_plans(user_id: int, status: Optional[str] = None, db: Session = Depends(get_db)):
    """获取随访计划列表"""
    query = db.query(FollowUpPlan).filter(FollowUpPlan.user_id == user_id)
    if status:
        query = query.filter(FollowUpPlan.status == status)
    plans = query.order_by(desc(FollowUpPlan.created_at)).all()
    return {"data": [_plan_to_dict(p) for p in plans]}


@router.post("/record")
def create_record(data: FollowUpRecordCreate, db: Session = Depends(get_db)):
    """录入随访记录"""
    plan = db.query(FollowUpPlan).filter(FollowUpPlan.id == data.plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="随访计划不存在")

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
        notes=data.notes,
    )

    # 更新计划
    plan.completed_visits += 1
    freq_days = FREQUENCY_DAYS.get(plan.frequency, 90)
    plan.next_follow_date = date.today() + timedelta(days=freq_days)
    record.next_follow_date = plan.next_follow_date

    db.add(record)
    db.commit()
    db.refresh(record)
    return {"success": True, "data": _record_to_dict(record)}


@router.get("/record/{user_id}")
def get_records(user_id: int, plan_id: Optional[int] = None, limit: int = 20,
                db: Session = Depends(get_db)):
    """获取随访记录"""
    query = db.query(FollowUpRecord).filter(FollowUpRecord.user_id == user_id)
    if plan_id:
        query = query.filter(FollowUpRecord.plan_id == plan_id)
    records = query.order_by(desc(FollowUpRecord.visit_date)).limit(limit).all()
    return {"data": [_record_to_dict(r) for r in records]}


def _plan_to_dict(p: FollowUpPlan) -> dict:
    return {
        "id": p.id, "user_id": p.user_id, "plan_name": p.plan_name,
        "disease_type": p.disease_type, "frequency": p.frequency,
        "risk_level": p.risk_level,
        "next_follow_date": str(p.next_follow_date) if p.next_follow_date else None,
        "total_visits": p.total_visits, "completed_visits": p.completed_visits,
        "status": p.status, "template": p.template,
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
    }


def _record_to_dict(r: FollowUpRecord) -> dict:
    return {
        "id": r.id, "plan_id": r.plan_id, "user_id": r.user_id,
        "visit_date": r.visit_date.strftime("%Y-%m-%d %H:%M") if r.visit_date else None,
        "visit_type": r.visit_type, "visitor": r.visitor,
        "vital_signs": r.vital_signs, "symptoms": r.symptoms,
        "lifestyle": r.lifestyle, "medication_review": r.medication_review,
        "exam_results": r.exam_results, "assessment": r.assessment,
        "ai_suggestion": r.ai_suggestion,
        "next_follow_date": str(r.next_follow_date) if r.next_follow_date else None,
        "notes": r.notes,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }
```

**Step 2: Register router in __init__.py and main.py**

Add `follow_up_router` following existing pattern.

**Step 3: Commit**

```bash
git add backend/app/api/follow_up.py backend/app/api/__init__.py backend/app/main.py
git commit -m "feat: add follow-up management API with disease templates"
```

---

## Task 12: 三师共管 API (干预方案 + 健康教育)

**Files:**
- Create: `backend/app/api/intervention.py`
- Create: `backend/app/api/education.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`

**Step 1: Create intervention API**

```python
# backend/app/api/intervention.py
"""干预方案API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import date

from ..database.base import get_db
from ..models.intervention import InterventionPlan

router = APIRouter(prefix="/api/intervention", tags=["干预方案"])


class InterventionPlanCreate(BaseModel):
    user_id: int
    role: str  # doctor/nutritionist/health_manager
    creator_name: Optional[str] = None
    plan_type: str  # medication/diet/exercise/comprehensive
    title: str
    content: Optional[dict] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class InterventionPlanUpdate(BaseModel):
    status: Optional[str] = None
    content: Optional[dict] = None
    title: Optional[str] = None
    end_date: Optional[date] = None


@router.post("/plan")
def create_plan(data: InterventionPlanCreate, db: Session = Depends(get_db)):
    """创建干预方案"""
    plan = InterventionPlan(
        **data.model_dump(),
        status="draft",
        ai_generated=False,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


@router.get("/plan/{user_id}")
def get_plans(user_id: int, role: Optional[str] = None, status: Optional[str] = None,
              db: Session = Depends(get_db)):
    """获取干预方案列表"""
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
        raise HTTPException(status_code=404, detail="方案不存在")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(plan, key, value)
    db.commit()
    db.refresh(plan)
    return {"success": True, "data": _plan_to_dict(plan)}


def _plan_to_dict(p: InterventionPlan) -> dict:
    return {
        "id": p.id, "user_id": p.user_id, "role": p.role,
        "creator_name": p.creator_name, "plan_type": p.plan_type,
        "title": p.title, "content": p.content,
        "ai_generated": p.ai_generated, "status": p.status,
        "start_date": str(p.start_date) if p.start_date else None,
        "end_date": str(p.end_date) if p.end_date else None,
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
    }
```

**Step 2: Create education API**

```python
# backend/app/api/education.py
"""健康教育API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional

from ..database.base import get_db
from ..models.intervention import HealthEducation

router = APIRouter(prefix="/api/education", tags=["健康教育"])


class EducationPush(BaseModel):
    user_id: int
    title: str
    content: str
    category: Optional[str] = None  # medication/diet/exercise/disease/lifestyle
    pushed_by: Optional[str] = None  # doctor/nutritionist/health_manager/system


@router.post("/push")
def push_education(data: EducationPush, db: Session = Depends(get_db)):
    """推送健康教育"""
    edu = HealthEducation(**data.model_dump())
    db.add(edu)
    db.commit()
    db.refresh(edu)
    return {"success": True, "data": _edu_to_dict(edu)}


@router.get("/{user_id}")
def get_educations(user_id: int, category: Optional[str] = None,
                   is_read: Optional[bool] = None, limit: int = 20,
                   db: Session = Depends(get_db)):
    """获取健康教育列表"""
    query = db.query(HealthEducation).filter(HealthEducation.user_id == user_id)
    if category:
        query = query.filter(HealthEducation.category == category)
    if is_read is not None:
        query = query.filter(HealthEducation.is_read == is_read)
    records = query.order_by(desc(HealthEducation.created_at)).limit(limit).all()
    return {"data": [_edu_to_dict(e) for e in records]}


@router.put("/{education_id}/read")
def mark_read(education_id: int, db: Session = Depends(get_db)):
    """标记已读"""
    edu = db.query(HealthEducation).filter(HealthEducation.id == education_id).first()
    if not edu:
        raise HTTPException(status_code=404, detail="内容不存在")
    edu.is_read = True
    db.commit()
    return {"success": True}


def _edu_to_dict(e: HealthEducation) -> dict:
    return {
        "id": e.id, "user_id": e.user_id, "title": e.title,
        "content": e.content, "category": e.category,
        "pushed_by": e.pushed_by, "is_read": e.is_read,
        "created_at": e.created_at.strftime("%Y-%m-%d %H:%M:%S") if e.created_at else None,
    }
```

**Step 3: Register both routers in __init__.py and main.py**

Add `intervention_router` and `education_router`.

**Step 4: Commit**

```bash
git add backend/app/api/intervention.py backend/app/api/education.py backend/app/api/__init__.py backend/app/main.py
git commit -m "feat: add intervention plan and health education APIs"
```

---

## Task 13: 效果评估 API

**Files:**
- Create: `backend/app/api/evaluation.py`
- Modify: `backend/app/api/__init__.py`
- Modify: `backend/app/main.py`

**Step 1: Create evaluation API**

```python
# backend/app/api/evaluation.py
"""效果评估API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, date, timedelta

from ..database.base import get_db
from ..models.evaluation import ControlRateRecord, Complication
from ..models import BloodGlucose, BloodPressure, User, MedicationLog
from ..models.follow_up import FollowUpPlan, FollowUpRecord

router = APIRouter(prefix="/api/evaluation", tags=["效果评估"])


class ComplicationCreate(BaseModel):
    user_id: int
    complication_type: str
    name: str
    diagnosed_date: Optional[date] = None
    severity: Optional[str] = None
    notes: Optional[str] = None


@router.post("/control-rate/{user_id}")
def generate_control_rate(user_id: int, period_type: str = "monthly", db: Session = Depends(get_db)):
    """生成控制率记录"""
    days = {"monthly": 30, "quarterly": 90, "annual": 365}.get(period_type, 30)
    period_end = date.today()
    period_start = period_end - timedelta(days=days)
    start_dt = datetime.combine(period_start, datetime.min.time())

    # 血糖控制率
    glucose_records = db.query(BloodGlucose).filter(
        and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_dt)
    ).all()
    glucose_total = len(glucose_records)
    glucose_in_target = sum(1 for r in glucose_records if r.value < 7.0)
    glucose_rate = round(glucose_in_target / glucose_total * 100, 1) if glucose_total > 0 else 0
    glucose_avg = round(sum(r.value for r in glucose_records) / glucose_total, 1) if glucose_total > 0 else 0
    hba1c_est = round((glucose_avg + 2.59) / 1.59, 1) if glucose_avg > 0 else None

    # 血压控制率
    bp_records = db.query(BloodPressure).filter(
        and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_dt)
    ).all()
    bp_total = len(bp_records)
    bp_in_target = sum(1 for r in bp_records if r.systolic < 140 and r.diastolic < 90)
    bp_rate = round(bp_in_target / bp_total * 100, 1) if bp_total > 0 else 0

    # 用药依从率
    med_logs = db.query(MedicationLog).filter(
        and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_dt)
    ).all()
    med_total = len(med_logs)
    med_taken = sum(1 for l in med_logs if l.status == "taken")
    med_adherence = round(med_taken / med_total * 100, 1) if med_total > 0 else 0

    # 综合评分
    score = glucose_rate * 0.3 + bp_rate * 0.3 + med_adherence * 0.4
    trend = "stable"  # 可扩展：与上一周期比较

    record = ControlRateRecord(
        user_id=user_id,
        period_type=period_type,
        period_start=period_start,
        period_end=period_end,
        glucose_control={"total_readings": glucose_total, "in_target": glucose_in_target, "rate": glucose_rate, "target": "<7.0 mmol/L"},
        bp_control={"total_readings": bp_total, "in_target": bp_in_target, "rate": bp_rate, "target": "<140/90 mmHg"},
        hba1c_estimate=hba1c_est,
        medication_adherence=med_adherence,
        overall_score=round(score, 1),
        trend=trend,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"success": True, "data": _control_rate_to_dict(record)}


@router.get("/control-rate/{user_id}")
def get_control_rates(user_id: int, limit: int = 12, db: Session = Depends(get_db)):
    """获取控制率历史"""
    records = db.query(ControlRateRecord).filter(
        ControlRateRecord.user_id == user_id
    ).order_by(desc(ControlRateRecord.created_at)).limit(limit).all()
    return {"data": [_control_rate_to_dict(r) for r in records]}


@router.post("/complication")
def add_complication(data: ComplicationCreate, db: Session = Depends(get_db)):
    """记录并发症"""
    comp = Complication(**data.model_dump())
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return {"success": True, "data": _complication_to_dict(comp)}


@router.get("/complication/{user_id}")
def get_complications(user_id: int, db: Session = Depends(get_db)):
    """获取并发症列表"""
    comps = db.query(Complication).filter(Complication.user_id == user_id).order_by(desc(Complication.created_at)).all()
    return {"data": [_complication_to_dict(c) for c in comps]}


@router.get("/kpi")
def get_kpi(db: Session = Depends(get_db)):
    """管理质量KPI（群体统计）"""
    users = db.query(User).all()
    total_patients = len(users)
    if total_patients == 0:
        return {"data": {"total_patients": 0}}

    # 取每个用户最近的控制率记录
    latest_records = []
    for user in users:
        record = db.query(ControlRateRecord).filter(
            ControlRateRecord.user_id == user.id
        ).order_by(desc(ControlRateRecord.created_at)).first()
        if record:
            latest_records.append(record)

    if not latest_records:
        return {"data": {"total_patients": total_patients, "message": "暂无评估数据，请先生成控制率记录"}}

    glucose_target = sum(1 for r in latest_records if r.glucose_control and r.glucose_control.get("rate", 0) >= 50)
    bp_target = sum(1 for r in latest_records if r.bp_control and r.bp_control.get("rate", 0) >= 60)
    med_target = sum(1 for r in latest_records if (r.medication_adherence or 0) >= 80)

    total_complications = db.query(Complication).count()

    return {
        "data": {
            "total_patients": total_patients,
            "evaluated_patients": len(latest_records),
            "glucose_control_rate": round(glucose_target / len(latest_records) * 100, 1),
            "bp_control_rate": round(bp_target / len(latest_records) * 100, 1),
            "medication_adherence_rate": round(med_target / len(latest_records) * 100, 1),
            "complication_count": total_complications,
            "avg_score": round(sum(r.overall_score or 0 for r in latest_records) / len(latest_records), 1),
        }
    }


def _control_rate_to_dict(r: ControlRateRecord) -> dict:
    return {
        "id": r.id, "user_id": r.user_id, "period_type": r.period_type,
        "period_start": str(r.period_start), "period_end": str(r.period_end),
        "glucose_control": r.glucose_control, "bp_control": r.bp_control,
        "hba1c_estimate": r.hba1c_estimate, "weight_change": r.weight_change,
        "medication_adherence": r.medication_adherence,
        "exercise_compliance": r.exercise_compliance,
        "overall_score": r.overall_score, "trend": r.trend,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }


def _complication_to_dict(c: Complication) -> dict:
    return {
        "id": c.id, "user_id": c.user_id,
        "complication_type": c.complication_type, "name": c.name,
        "diagnosed_date": str(c.diagnosed_date) if c.diagnosed_date else None,
        "severity": c.severity, "status": c.status, "notes": c.notes,
        "created_at": c.created_at.strftime("%Y-%m-%d %H:%M:%S") if c.created_at else None,
    }
```

**Step 2: Register router**

Add `evaluation_router` in __init__.py and main.py.

**Step 3: Commit**

```bash
git add backend/app/api/evaluation.py backend/app/api/__init__.py backend/app/main.py
git commit -m "feat: add evaluation API with control rate and KPI endpoints"
```

---

## Task 14: 前端 API 层扩展

**Files:**
- Modify: `frontend/src/api/index.ts`

**Step 1: Add all new API definitions**

Append to `frontend/src/api/index.ts` (before `export default api`):

```typescript
// ========== Patient Profile API ==========
export const patientAPI = {
  createProfile: (data: any) => api.post('/patient/profile', data),
  getProfile: (userId: number) => api.get(`/patient/profile/${userId}`),
  riskFactors: (userId: number) => api.get(`/patient/risk-factors/${userId}`),
}

// ========== Alert API ==========
export const alertAPI = {
  list: (userId: number, params?: any) => api.get(`/alert/${userId}`, { params }),
  unreadCount: (userId: number) => api.get(`/alert/unread-count/${userId}`),
  markRead: (alertId: number) => api.put(`/alert/${alertId}/read`),
  handle: (alertId: number, data: any) => api.put(`/alert/${alertId}/handle`, data),
  getRules: (userId: number) => api.get(`/alert/rules/${userId}`),
  createRule: (data: any) => api.post('/alert/rules', data),
}

// ========== Device API ==========
export const deviceAPI = {
  bind: (data: any) => api.post('/device/bind', data),
  list: (userId: number) => api.get(`/device/${userId}`),
  unbind: (deviceId: number) => api.delete(`/device/${deviceId}`),
  uploadData: (data: any) => api.post('/device/data', data),
}

// ========== Follow-up API ==========
export const followUpAPI = {
  getTemplates: () => api.get('/follow-up/templates'),
  createPlan: (data: any) => api.post('/follow-up/plan', data),
  getPlans: (userId: number, status?: string) => api.get(`/follow-up/plan/${userId}`, { params: { status } }),
  createRecord: (data: any) => api.post('/follow-up/record', data),
  getRecords: (userId: number, planId?: number) => api.get(`/follow-up/record/${userId}`, { params: { plan_id: planId } }),
}

// ========== Intervention API ==========
export const interventionAPI = {
  createPlan: (data: any) => api.post('/intervention/plan', data),
  getPlans: (userId: number, role?: string) => api.get(`/intervention/plan/${userId}`, { params: { role } }),
  updatePlan: (planId: number, data: any) => api.put(`/intervention/plan/${planId}`, data),
}

// ========== Education API ==========
export const educationAPI = {
  push: (data: any) => api.post('/education/push', data),
  list: (userId: number, params?: any) => api.get(`/education/${userId}`, { params }),
  markRead: (educationId: number) => api.put(`/education/${educationId}/read`),
}

// ========== Evaluation API ==========
export const evaluationAPI = {
  generateControlRate: (userId: number, periodType = 'monthly') => api.post(`/evaluation/control-rate/${userId}`, null, { params: { period_type: periodType } }),
  getControlRates: (userId: number) => api.get(`/evaluation/control-rate/${userId}`),
  addComplication: (data: any) => api.post('/evaluation/complication', data),
  getComplications: (userId: number) => api.get(`/evaluation/complication/${userId}`),
  getKPI: () => api.get('/evaluation/kpi'),
}
```

**Step 2: Commit**

```bash
git add frontend/src/api/index.ts
git commit -m "feat: add frontend API definitions for all 6 new modules"
```

---

## Task 15: 前端路由 + Home.vue 侧边栏 + 角色切换器

**Files:**
- Modify: `frontend/src/router/index.ts`
- Modify: `frontend/src/views/Home.vue`

**Step 1: Add routes**

Add to the `children` array in `frontend/src/router/index.ts`:

```typescript
      {
        path: '/patient-profile',
        name: 'PatientProfile',
        component: () => import('@/views/PatientProfile.vue')
      },
      {
        path: '/alerts',
        name: 'Alerts',
        component: () => import('@/views/Alerts.vue')
      },
      {
        path: '/devices',
        name: 'Devices',
        component: () => import('@/views/Devices.vue')
      },
      {
        path: '/follow-up',
        name: 'FollowUp',
        component: () => import('@/views/FollowUp.vue')
      },
      {
        path: '/intervention',
        name: 'Intervention',
        component: () => import('@/views/Intervention.vue')
      },
      {
        path: '/education',
        name: 'Education',
        component: () => import('@/views/Education.vue')
      },
      {
        path: '/evaluation',
        name: 'Evaluation',
        component: () => import('@/views/Evaluation.vue')
      }
```

**Step 2: Rewrite Home.vue with role switcher and role-filtered menu**

Complete rewrite of `frontend/src/views/Home.vue` adding:
- `currentRole` ref with `provide('currentRole', currentRole)` for child components
- Role switcher dropdown in header (医生/营养师/健康管理师)
- Alert bell icon with unread badge in header
- Menu items filtered by `visibleFor` array per role
- Full menu: AI助手, 健康概览, 慢病建档, 健康数据, 预警中心, 设备管理, 随访管理, 干预方案, 健康教育, 健康报告, 健康目标, 效果评估
- `pageTitle` map updated

Check available icons first: `Bell, FirstAidKit, Monitor, Connection, EditPen, Reading, PieChart` from `@element-plus/icons-vue` (verify they exist in the installed package).

**Step 3: Commit**

```bash
git add frontend/src/router/index.ts frontend/src/views/Home.vue
git commit -m "feat: add routes and role-based sidebar navigation"
```

---

## Task 16-21: Create 6 new Vue pages

Each page follows existing patterns (el-card, el-table, el-dialog, el-form). Create these one at a time:

### Task 16: PatientProfile.vue (慢病建档)
- Create: `frontend/src/views/PatientProfile.vue`
- Content: 建档表单 (病种checkbox-group, 家族史checkbox-group, 危险因素checkbox-group, 过敏史textarea, 既往病史textarea, 确诊日期date-picker, 管理医生input, 基线数据JSON display) + 风险评估结果展示(评分+等级+详情列表)
- Commit: `feat: add PatientProfile page`

### Task 17: Alerts.vue (预警中心)
- Create: `frontend/src/views/Alerts.vue`
- Content: 预警列表table (severity tag, alert_type, title, message, is_read/is_handled status, created_at) + 过滤器 (severity dropdown, is_read toggle) + 处理dialog (handled_by input, handled_note textarea)
- Commit: `feat: add Alerts page`

### Task 18: Devices.vue (设备管理)
- Create: `frontend/src/views/Devices.vue`
- Content: 设备卡片grid (el-card per device: icon by type, name, brand, SN, status tag, last_sync_at, unbind button) + 绑定dialog (device_type select, device_name input, device_sn input, brand input) + 模拟上传button
- Commit: `feat: add Devices page`

### Task 19: FollowUp.vue (随访管理)
- Create: `frontend/src/views/FollowUp.vue`
- Content: 两个tab (计划列表 + 随访记录). 计划tab: plan cards (disease tag, frequency, next date, progress=completed/total, status tag) + 创建dialog (disease_type select auto-fills template). 记录tab: 结构化表单 (vital_signs inputs, symptoms checkbox-group from template, lifestyle radios, medication_review, assessment radio) + 记录列表timeline
- Commit: `feat: add FollowUp page`

### Task 20: Intervention.vue (干预方案)
- Create: `frontend/src/views/Intervention.vue`
- Content: 方案卡片列表 (role tag, plan_type tag, title, status tag, content preview, dates) + 创建dialog (role select, plan_type select, title input, content JSON editor/textarea) + 状态更新buttons
- Commit: `feat: add Intervention page`

### Task 21: Education.vue (健康教育)
- Create: `frontend/src/views/Education.vue`
- Content: 教育内容列表 (category tag, title, pushed_by, is_read tag, created_at) + 推送dialog (title input, content textarea, category select) + 内容详情drawer/dialog + 标记已读
- Commit: `feat: add Education page`

### Task 22: Evaluation.vue (效果评估)
- Create: `frontend/src/views/Evaluation.vue`
- Content: 两个tab. 个体Tab: 控制率卡片 (glucose_rate, bp_rate, med_adherence, overall_score) + 控制率折线图 ECharts + 并发症table + 生成控制率button. KPI Tab: KPI卡片 (6个指标用el-progress环形) + 群体统计summary
- Commit: `feat: add Evaluation page`

---

## Task 23: 数据库迁移 + 默认预警规则 + 验证

**Files:**
- Create: `backend/migrate_p1.py`

**Step 1: Create migration script**

```python
# backend/migrate_p1.py
"""P1迁移脚本 - 创建新表 + 插入默认预警规则"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from app.database.base import engine, Base, SessionLocal
from app.models import *
from app.models.patient_profile import PatientProfile
from app.models.alert import Alert, AlertRule
from app.models.device import Device
from app.models.follow_up import FollowUpPlan, FollowUpRecord
from app.models.intervention import InterventionPlan, HealthEducation
from app.models.evaluation import ControlRateRecord, Complication

def migrate():
    print("Creating new tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created.")

    db = SessionLocal()
    # 插入默认预警规则
    if db.query(AlertRule).count() == 0:
        rules = [
            AlertRule(metric_type="blood_glucose", condition="gt", threshold_value=16.7, severity="emergency"),
            AlertRule(metric_type="blood_glucose", condition="lt", threshold_value=3.0, severity="emergency"),
            AlertRule(metric_type="blood_glucose", condition="gt", threshold_value=10.0, severity="warning"),
            AlertRule(metric_type="blood_pressure_systolic", condition="gt", threshold_value=180, severity="emergency"),
            AlertRule(metric_type="blood_pressure_systolic", condition="gt", threshold_value=140, severity="warning"),
        ]
        db.add_all(rules)
        db.commit()
        print(f"Inserted {len(rules)} default alert rules.")
    else:
        print("Alert rules already exist, skipping.")
    db.close()

if __name__ == "__main__":
    migrate()
    print("P1 migration complete!")
```

**Step 2: Run migration**

Run: `cd /d/users/kevin/fusiontech/project/agent/backend && PYTHONIOENCODING=utf-8 python migrate_p1.py`
Expected: Tables created, 5 default rules inserted.

**Step 3: Restart backend**

Kill existing uvicorn process and restart.

**Step 4: Test key endpoints**

```bash
curl -s http://localhost:8000/api/patient/profile/1 | python -m json.tool
curl -s http://localhost:8000/api/alert/1 | python -m json.tool
curl -s http://localhost:8000/api/device/1 | python -m json.tool
curl -s http://localhost:8000/api/follow-up/templates | python -m json.tool
curl -s http://localhost:8000/api/evaluation/kpi | python -m json.tool
```

**Step 5: Commit**

```bash
git add backend/migrate_p1.py
git commit -m "feat: add P1 migration script with default alert rules"
```

---

## Summary

**Total Tasks:** 23
**New files:** ~20 (5 models, 8 APIs, 1 service, 7 Vue pages, 2 scripts)
**Modified files:** ~6 (models/__init__, api/__init__, main.py, database/base.py, health.py, api/index.ts, router, Home.vue)
**New models:** PatientProfile, Alert, AlertRule, Device, FollowUpPlan, FollowUpRecord, InterventionPlan, HealthEducation, ControlRateRecord, Complication (10 tables)
**New API endpoints:** ~30
**New Vue pages:** 7 (PatientProfile, Alerts, Devices, FollowUp, Intervention, Education, Evaluation)
