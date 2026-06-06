"""
综合种子数据脚本 - 创建10位多样化慢病患者及其完整数据
包括: 用户、患者档案、血糖、血压、体重、用药、服药记录、饮食、运动、
      随访计划、随访记录、达标率、设备绑定、并发症
"""

import random
import sys
from datetime import datetime, timedelta, date

from app.database import SessionLocal, init_db
from app.models import (
    User, BloodGlucose, BloodPressure, Weight,
    Medication, MedicationLog, DietRecord, ExerciseRecord,
    PatientProfile, Device,
    FollowUpPlan, FollowUpRecord,
    ControlRateRecord, Complication,
)
from app.models.user import DiseaseType
from app.models.health_data import MeasurementType

# 固定随机种子, 保证可复现
random.seed(42)

NOW = datetime.now()
TODAY = date.today()


# ───────────────────────── 患者定义 ─────────────────────────
PATIENTS = [
    {
        "id": 2, "username": "liming", "name": "李明", "age": 55,
        "gender": "男", "height": 172, "diseases": ["hypertension"],
        "disease_type": DiseaseType.HYPERTENSION, "risk_level": "medium",
        "phone": "13901001002", "email": "liming@example.com",
    },
    {
        "id": 3, "username": "wangfang", "name": "王芳", "age": 62,
        "gender": "女", "height": 158, "diseases": ["diabetes"],
        "disease_type": DiseaseType.DIABETES, "risk_level": "high",
        "phone": "13901001003", "email": "wangfang@example.com",
    },
    {
        "id": 4, "username": "zhangwei", "name": "张伟", "age": 48,
        "gender": "男", "height": 175, "diseases": ["hypertension", "diabetes"],
        "disease_type": DiseaseType.BOTH, "risk_level": "high",
        "phone": "13901001004", "email": "zhangwei@example.com",
    },
    {
        "id": 5, "username": "liuli", "name": "刘丽", "age": 70,
        "gender": "女", "height": 155, "diseases": ["hypertension"],
        "disease_type": DiseaseType.HYPERTENSION, "risk_level": "critical",
        "phone": "13901001005", "email": "liuli@example.com",
    },
    {
        "id": 6, "username": "chenqiang", "name": "陈强", "age": 45,
        "gender": "男", "height": 178, "diseases": ["diabetes"],
        "disease_type": DiseaseType.DIABETES, "risk_level": "medium",
        "phone": "13901001006", "email": "chenqiang@example.com",
    },
    {
        "id": 7, "username": "zhaomin", "name": "赵敏", "age": 58,
        "gender": "女", "height": 160, "diseases": ["hypertension", "diabetes"],
        "disease_type": DiseaseType.BOTH, "risk_level": "high",
        "phone": "13901001007", "email": "zhaomin@example.com",
    },
    {
        "id": 8, "username": "zhoujie", "name": "周杰", "age": 52,
        "gender": "男", "height": 170, "diseases": ["chd"],
        "disease_type": DiseaseType.HYPERTENSION, "risk_level": "high",
        "phone": "13901001008", "email": "zhoujie@example.com",
    },
    {
        "id": 9, "username": "wuting", "name": "吴婷", "age": 65,
        "gender": "女", "height": 156, "diseases": ["copd"],
        "disease_type": DiseaseType.HYPERTENSION, "risk_level": "medium",
        "phone": "13901001009", "email": "wuting@example.com",
    },
    {
        "id": 10, "username": "sunlei", "name": "孙磊", "age": 50,
        "gender": "男", "height": 180, "diseases": ["hypertension"],
        "disease_type": DiseaseType.HYPERTENSION, "risk_level": "low",
        "phone": "13901001010", "email": "sunlei@example.com",
    },
    {
        "id": 11, "username": "huanglihua", "name": "黄丽华", "age": 60,
        "gender": "女", "height": 162, "diseases": ["diabetes"],
        "disease_type": DiseaseType.DIABETES, "risk_level": "medium",
        "phone": "13901001011", "email": "huanglihua@example.com",
    },
]

# ───────────────────────── 药物库 ─────────────────────────
MEDS_BY_DISEASE = {
    "hypertension": [
        {"name": "硝苯地平", "dosage": "30mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "降血压-钙通道阻滞剂",
         "side_effects": "可能引起头痛、面部潮红"},
        {"name": "缬沙坦", "dosage": "80mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "降血压-ARB类",
         "side_effects": "可能引起头晕"},
        {"name": "氨氯地平", "dosage": "5mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "降血压-钙通道阻滞剂",
         "side_effects": "可能引起踝部水肿"},
        {"name": "厄贝沙坦", "dosage": "150mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "降血压-ARB类",
         "side_effects": "可能引起低血压"},
    ],
    "diabetes": [
        {"name": "二甲双胍", "dosage": "500mg", "frequency": "每日两次",
         "time_slots": ["08:00", "20:00"], "purpose": "降血糖-双胍类",
         "side_effects": "可能引起胃肠不适"},
        {"name": "格列美脲", "dosage": "2mg", "frequency": "每日一次",
         "time_slots": ["07:30"], "purpose": "降血糖-磺脲类",
         "side_effects": "可能引起低血糖"},
        {"name": "阿卡波糖", "dosage": "50mg", "frequency": "每日三次",
         "time_slots": ["07:30", "12:00", "18:00"], "purpose": "降血糖-糖苷酶抑制剂",
         "side_effects": "可能引起腹胀、排气增多"},
        {"name": "达格列净", "dosage": "10mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "降血糖-SGLT2抑制剂",
         "side_effects": "可能引起泌尿系统感染"},
    ],
    "chd": [
        {"name": "阿司匹林", "dosage": "100mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "抗血小板聚集",
         "side_effects": "可能引起胃肠道出血"},
        {"name": "阿托伐他汀", "dosage": "20mg", "frequency": "每日一次",
         "time_slots": ["21:00"], "purpose": "降血脂-他汀类",
         "side_effects": "可能引起肌肉酸痛"},
        {"name": "氯吡格雷", "dosage": "75mg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "抗血小板聚集",
         "side_effects": "可能引起皮疹、出血倾向"},
    ],
    "copd": [
        {"name": "沙美特罗", "dosage": "50μg", "frequency": "每日两次",
         "time_slots": ["08:00", "20:00"], "purpose": "支气管扩张-LABA",
         "side_effects": "可能引起心悸、手抖"},
        {"name": "布地奈德", "dosage": "200μg", "frequency": "每日两次",
         "time_slots": ["08:00", "20:00"], "purpose": "吸入性糖皮质激素",
         "side_effects": "可能引起口腔念珠菌感染"},
        {"name": "噻托溴铵", "dosage": "18μg", "frequency": "每日一次",
         "time_slots": ["08:00"], "purpose": "支气管扩张-LAMA",
         "side_effects": "可能引起口干"},
    ],
}

# ───────────────────────── 饮食模板 ─────────────────────────
BREAKFAST_OPTIONS = [
    [
        {"name": "全麦面包", "amount": "2片", "calories": 140},
        {"name": "鸡蛋", "amount": "1个", "calories": 75},
        {"name": "豆浆", "amount": "300ml", "calories": 90},
    ],
    [
        {"name": "小米粥", "amount": "300ml", "calories": 100},
        {"name": "花卷", "amount": "1个", "calories": 120},
        {"name": "咸鸭蛋", "amount": "半个", "calories": 60},
    ],
    [
        {"name": "燕麦片", "amount": "50g", "calories": 180},
        {"name": "牛奶", "amount": "250ml", "calories": 150},
        {"name": "核桃", "amount": "3颗", "calories": 80},
    ],
    [
        {"name": "杂粮馒头", "amount": "1个", "calories": 130},
        {"name": "豆腐脑", "amount": "1碗", "calories": 70},
        {"name": "拌黄瓜", "amount": "100g", "calories": 30},
    ],
]

LUNCH_OPTIONS = [
    [
        {"name": "杂粮饭", "amount": "150g", "calories": 170},
        {"name": "清蒸鱼", "amount": "100g", "calories": 120},
        {"name": "炒青菜", "amount": "200g", "calories": 60},
    ],
    [
        {"name": "糙米饭", "amount": "150g", "calories": 165},
        {"name": "西红柿炒鸡蛋", "amount": "150g", "calories": 140},
        {"name": "清炒西兰花", "amount": "150g", "calories": 45},
    ],
    [
        {"name": "荞麦面", "amount": "200g", "calories": 200},
        {"name": "红烧豆腐", "amount": "150g", "calories": 130},
        {"name": "凉拌木耳", "amount": "100g", "calories": 40},
    ],
    [
        {"name": "米饭", "amount": "120g", "calories": 150},
        {"name": "鸡胸肉", "amount": "100g", "calories": 130},
        {"name": "炒时蔬", "amount": "200g", "calories": 55},
        {"name": "紫菜蛋花汤", "amount": "1碗", "calories": 35},
    ],
]

DINNER_OPTIONS = [
    [
        {"name": "小米粥", "amount": "300ml", "calories": 90},
        {"name": "蔬菜沙拉", "amount": "200g", "calories": 60},
        {"name": "蒸南瓜", "amount": "100g", "calories": 30},
    ],
    [
        {"name": "杂粮粥", "amount": "300ml", "calories": 100},
        {"name": "清蒸虾", "amount": "100g", "calories": 90},
        {"name": "炒豆芽", "amount": "150g", "calories": 40},
    ],
    [
        {"name": "面条", "amount": "150g", "calories": 180},
        {"name": "番茄鸡蛋卤", "amount": "100g", "calories": 80},
        {"name": "拌菠菜", "amount": "100g", "calories": 30},
    ],
    [
        {"name": "红薯", "amount": "150g", "calories": 130},
        {"name": "清炒苦瓜", "amount": "150g", "calories": 35},
        {"name": "鱼汤", "amount": "1碗", "calories": 60},
    ],
]

# ───────────────────────── 家族史选项 ─────────────────────────
FAMILY_HISTORY_OPTIONS = [
    {"hypertension": True, "diabetes": False, "chd": False, "stroke": False},
    {"hypertension": True, "diabetes": True, "chd": False, "stroke": False},
    {"hypertension": False, "diabetes": True, "chd": False, "stroke": False},
    {"hypertension": True, "diabetes": False, "chd": True, "stroke": False},
    {"hypertension": False, "diabetes": False, "chd": False, "stroke": True},
    {"hypertension": False, "diabetes": True, "chd": True, "stroke": False},
    {"hypertension": True, "diabetes": True, "chd": True, "stroke": False},
    {"hypertension": False, "diabetes": False, "chd": False, "stroke": False},
]

# ───────────────────────── 过敏史选项 ─────────────────────────
ALLERGY_OPTIONS = [
    "无", "青霉素过敏", "磺胺类过敏", "海鲜过敏", "花粉过敏",
    "阿莫西林过敏", "无已知过敏", "碘造影剂过敏",
]

# ───────────────────────── 管理医生 ─────────────────────────
DOCTORS = ["李华医生", "王建国医生", "张敏医生", "刘红医生", "陈伟医生"]

# ───────────────────────── 并发症患者 (high/critical) ─────────────────────────
# 选择 user_id 5 (critical), 4 (high), 3 (high) 各添加一项并发症
COMPLICATION_PATIENTS = {
    5: {"complication_type": "cardiovascular", "name": "脑梗塞后遗症",
        "severity": "moderate", "status": "stable",
        "notes": "2023年脑梗塞，经治疗后遗留右侧肢体轻度活动障碍"},
    4: {"complication_type": "renal", "name": "糖尿病肾病II期",
        "severity": "mild", "status": "active",
        "notes": "微量白蛋白尿，肾功能正常"},
    3: {"complication_type": "ophthalmic", "name": "糖尿病视网膜病变I期",
        "severity": "mild", "status": "active",
        "notes": "眼底检查发现微血管瘤，视力尚可"},
}

# ───────────────────────── 设备绑定 (6位患者) ─────────────────────────
DEVICE_BINDINGS = {
    2: [
        {"device_type": "bp_monitor", "device_name": "欧姆龙上臂式血压计",
         "device_sn": "BP-OMR-20240001", "brand": "欧姆龙"},
    ],
    3: [
        {"device_type": "glucometer", "device_name": "三诺安稳血糖仪",
         "device_sn": "BG-SAN-20240002", "brand": "三诺"},
    ],
    4: [
        {"device_type": "bp_monitor", "device_name": "鱼跃电子血压计",
         "device_sn": "BP-YUY-20240003", "brand": "鱼跃"},
        {"device_type": "glucometer", "device_name": "罗氏血糖仪",
         "device_sn": "BG-ROC-20240004", "brand": "罗氏"},
    ],
    5: [
        {"device_type": "bp_monitor", "device_name": "欧姆龙臂式血压计",
         "device_sn": "BP-OMR-20240005", "brand": "欧姆龙"},
    ],
    7: [
        {"device_type": "bp_monitor", "device_name": "九安智能血压计",
         "device_sn": "BP-JAN-20240006", "brand": "九安"},
        {"device_type": "glucometer", "device_name": "强生稳捷血糖仪",
         "device_sn": "BG-JNJ-20240007", "brand": "强生"},
    ],
    11: [
        {"device_type": "glucometer", "device_name": "雅培瞬感血糖仪",
         "device_sn": "BG-ABT-20240008", "brand": "雅培"},
    ],
}


# ═════════════════════════ 辅助函数 ═════════════════════════

def random_datetime_in_last_n_days(n_days: int, hour_range=(6, 22)) -> datetime:
    """在最近n天内随机生成一个datetime"""
    day_offset = random.randint(0, n_days - 1)
    h = random.randint(hour_range[0], hour_range[1])
    m = random.randint(0, 59)
    dt = NOW - timedelta(days=day_offset)
    return dt.replace(hour=h, minute=m, second=0, microsecond=0)


def random_date_in_last_n_days(n_days: int) -> date:
    """在最近n天内随机生成一个date"""
    day_offset = random.randint(0, n_days - 1)
    return TODAY - timedelta(days=day_offset)


def sorted_datetimes(n: int, n_days: int, hour_range=(6, 22)):
    """生成n个排序好的datetime, 分布在最近n_days天内"""
    dts = [random_datetime_in_last_n_days(n_days, hour_range) for _ in range(n)]
    dts.sort()
    return dts


def has_disease(patient: dict, disease: str) -> bool:
    return disease in patient["diseases"]


# ═════════════════════════ 数据生成函数 ═════════════════════════

def create_user(db, p: dict) -> User:
    """创建用户"""
    user = User(
        username=p["username"],
        name=p["name"],
        age=p["age"],
        gender=p["gender"],
        height=p["height"],
        disease_type=p["disease_type"],
        diagnosis_date=NOW - timedelta(days=random.randint(365, 365 * 5)),
        phone=p["phone"],
        email=p["email"],
    )
    db.add(user)
    db.flush()
    return user


def create_patient_profile(db, user: User, p: dict):
    """创建患者档案"""
    family_history = random.choice(FAMILY_HISTORY_OPTIONS)
    risk_factors = {
        "smoking": random.choice([True, False]),
        "drinking": random.choice([True, False]),
        "sedentary": random.choice([True, False]),
    }
    allergy = random.choice(ALLERGY_OPTIONS)
    doctor = random.choice(DOCTORS)

    # 基线数据
    height_m = p["height"] / 100
    base_weight = round(random.uniform(55, 85), 1)
    bmi = round(base_weight / (height_m ** 2), 1)
    baseline_data = {
        "weight": base_weight,
        "bmi": bmi,
        "waist": random.randint(70, 100),
        "fasting_glucose": round(random.uniform(5.5, 9.0), 1),
        "hba1c": round(random.uniform(5.5, 9.5), 1),
        "systolic_bp": random.randint(120, 160),
        "diastolic_bp": random.randint(75, 100),
    }

    medical_history_parts = []
    if has_disease(p, "hypertension"):
        medical_history_parts.append("高血压病史")
    if has_disease(p, "diabetes"):
        medical_history_parts.append("2型糖尿病病史")
    if has_disease(p, "chd"):
        medical_history_parts.append("冠心病病史")
    if has_disease(p, "copd"):
        medical_history_parts.append("慢性阻塞性肺疾病病史")
    medical_history = "，".join(medical_history_parts) + "，规律服药治疗中。"

    profile = PatientProfile(
        user_id=user.id,
        diseases=p["diseases"],
        family_history=family_history,
        risk_factors=risk_factors,
        allergy_history=allergy,
        medical_history=medical_history,
        diagnosis_date=user.diagnosis_date.date() if user.diagnosis_date else TODAY - timedelta(days=730),
        managing_doctor=doctor,
        risk_level=p["risk_level"],
        baseline_data=baseline_data,
    )
    db.add(profile)
    db.flush()
    return profile


def create_blood_glucose_records(db, user: User, p: dict):
    """创建血糖记录"""
    is_diabetic = has_disease(p, "diabetes")
    count = random.randint(15, 25)

    measurement_types = [
        MeasurementType.FASTING,
        MeasurementType.AFTER_MEAL,
        MeasurementType.RANDOM,
        MeasurementType.BEFORE_SLEEP,
    ]

    hour_map = {
        MeasurementType.FASTING: (6, 8),
        MeasurementType.AFTER_MEAL: (10, 14),
        MeasurementType.RANDOM: (9, 18),
        MeasurementType.BEFORE_SLEEP: (21, 23),
    }

    records = []
    for i in range(count):
        day_offset = random.randint(0, 89)
        mtype = random.choice(measurement_types)
        h_lo, h_hi = hour_map[mtype]
        h = random.randint(h_lo, h_hi)
        m = random.randint(0, 59)

        dt = NOW - timedelta(days=day_offset)
        dt = dt.replace(hour=h, minute=m, second=0, microsecond=0)

        if is_diabetic:
            if mtype == MeasurementType.FASTING:
                value = round(random.uniform(5.0, 11.0), 1)
            elif mtype == MeasurementType.AFTER_MEAL:
                value = round(random.uniform(7.0, 15.0), 1)
            else:
                value = round(random.uniform(5.5, 13.0), 1)
        else:
            if mtype == MeasurementType.FASTING:
                value = round(random.uniform(4.5, 6.5), 1)
            elif mtype == MeasurementType.AFTER_MEAL:
                value = round(random.uniform(5.5, 7.5), 1)
            else:
                value = round(random.uniform(4.8, 7.0), 1)

        record = BloodGlucose(
            user_id=user.id,
            value=value,
            measurement_type=mtype,
            measured_at=dt,
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_blood_pressure_records(db, user: User, p: dict):
    """创建血压记录"""
    is_hypertensive = has_disease(p, "hypertension")
    count = random.randint(10, 20)

    records = []
    for i in range(count):
        day_offset = random.randint(0, 89)
        is_morning = random.choice([True, False])
        h = random.randint(6, 9) if is_morning else random.randint(17, 21)
        m = random.randint(0, 59)

        dt = NOW - timedelta(days=day_offset)
        dt = dt.replace(hour=h, minute=m, second=0, microsecond=0)

        if is_hypertensive:
            systolic = random.randint(120, 180)
            diastolic = random.randint(75, 110)
        else:
            systolic = random.randint(100, 140)
            diastolic = random.randint(60, 90)

        heart_rate = random.randint(58, 95)

        record = BloodPressure(
            user_id=user.id,
            systolic=systolic,
            diastolic=diastolic,
            heart_rate=heart_rate,
            measured_at=dt,
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_weight_records(db, user: User, p: dict):
    """创建体重记录"""
    count = random.randint(5, 8)
    height_m = p["height"] / 100

    # 基础体重根据身高和性别
    if p["gender"] == "男":
        base_weight = round(p["height"] * 0.42 + random.uniform(-5, 8), 1)
    else:
        base_weight = round(p["height"] * 0.38 + random.uniform(-5, 5), 1)

    # 限制在 50-90 范围内
    base_weight = max(50.0, min(90.0, base_weight))

    records = []
    for i in range(count):
        day_offset = random.randint(0, 89)
        dt = NOW - timedelta(days=day_offset)
        dt = dt.replace(hour=7, minute=random.randint(0, 30), second=0, microsecond=0)

        value = round(base_weight + random.uniform(-1.5, 1.5), 1)
        bmi = round(value / (height_m ** 2), 1)

        record = Weight(
            user_id=user.id,
            value=value,
            bmi=bmi,
            measured_at=dt,
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_medications(db, user: User, p: dict):
    """创建药物信息, 每位患者 2-3 种"""
    all_meds_pool = []
    for disease in p["diseases"]:
        pool = MEDS_BY_DISEASE.get(disease, [])
        all_meds_pool.extend(pool)

    # 如果药物池不够, 补充一些通用药物
    if len(all_meds_pool) < 2:
        all_meds_pool.extend(MEDS_BY_DISEASE["hypertension"][:2])

    med_count = random.randint(2, min(3, len(all_meds_pool)))
    selected = random.sample(all_meds_pool, med_count)

    meds = []
    for med_data in selected:
        med = Medication(
            user_id=user.id,
            name=med_data["name"],
            dosage=med_data["dosage"],
            frequency=med_data["frequency"],
            time_slots=med_data["time_slots"],
            purpose=med_data["purpose"],
            start_date=TODAY - timedelta(days=random.randint(90, 365)),
            side_effects=med_data["side_effects"],
            is_active=True,
        )
        db.add(med)
        meds.append(med)

    db.flush()
    return meds


def create_medication_logs(db, user: User, meds: list):
    """创建服药打卡记录, 20-40条"""
    target_count = random.randint(20, 40)
    logs = []
    count = 0

    # 从所有药物和时间段中生成日志
    days_range = list(range(0, 90))
    random.shuffle(days_range)

    for day_offset in days_range:
        if count >= target_count:
            break
        for med in meds:
            if count >= target_count:
                break
            for slot in (med.time_slots or []):
                if count >= target_count:
                    break
                h, m = map(int, slot.split(":"))
                sched_time = (NOW - timedelta(days=day_offset)).replace(
                    hour=h, minute=m, second=0, microsecond=0
                )

                # 85% taken, 10% missed, 5% skipped
                r = random.random()
                if r < 0.85:
                    status = "taken"
                    taken_time = sched_time + timedelta(minutes=random.randint(0, 20))
                elif r < 0.95:
                    status = "missed"
                    taken_time = None
                else:
                    status = "skipped"
                    taken_time = None

                log = MedicationLog(
                    user_id=user.id,
                    medication_id=med.id,
                    scheduled_time=sched_time,
                    taken_time=taken_time,
                    status=status,
                )
                db.add(log)
                logs.append(log)
                count += 1

    db.flush()
    return logs


def create_diet_records(db, user: User, p: dict):
    """创建饮食记录, 3-5条"""
    count = random.randint(3, 5)
    records = []

    used_days = random.sample(range(0, 30), count)

    for day_offset in used_days:
        meal_type = random.choice(["breakfast", "lunch", "dinner"])
        if meal_type == "breakfast":
            items = random.choice(BREAKFAST_OPTIONS)
            hour = 7
        elif meal_type == "lunch":
            items = random.choice(LUNCH_OPTIONS)
            hour = 12
        else:
            items = random.choice(DINNER_OPTIONS)
            hour = 18

        meal_time = (NOW - timedelta(days=day_offset)).replace(
            hour=hour, minute=random.randint(0, 45), second=0, microsecond=0
        )

        total_cal = sum(i["calories"] for i in items)
        # 简化的营养数据
        total_carbs = round(total_cal * 0.5 / 4, 1)    # 约50%碳水
        total_protein = round(total_cal * 0.2 / 4, 1)   # 约20%蛋白质
        total_fat = round(total_cal * 0.3 / 9, 1)       # 约30%脂肪
        total_sodium = round(random.uniform(400, 900), 0)

        record = DietRecord(
            user_id=user.id,
            meal_type=meal_type,
            food_items=items,
            total_calories=total_cal,
            total_carbs=total_carbs,
            total_protein=total_protein,
            total_fat=total_fat,
            total_sodium=total_sodium,
            meal_time=meal_time,
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_exercise_records(db, user: User, p: dict):
    """创建运动记录, 3-5条"""
    count = random.randint(3, 5)
    exercise_types = ["walking", "tai_chi", "swimming", "cycling"]
    cal_rates = {"walking": 4.0, "tai_chi": 3.5, "swimming": 7.0, "cycling": 6.0}
    records = []

    used_days = random.sample(range(0, 30), count)

    for day_offset in used_days:
        etype = random.choice(exercise_types)
        duration = random.choice([20, 30, 40, 45, 60])
        intensity = random.choice(["low", "medium", "high"])
        cal = round(cal_rates.get(etype, 5.0) * duration, 1)

        exercise_time = (NOW - timedelta(days=day_offset)).replace(
            hour=random.choice([6, 7, 14, 16, 17]), minute=0, second=0, microsecond=0
        )

        record = ExerciseRecord(
            user_id=user.id,
            exercise_type=etype,
            duration=duration,
            intensity=intensity,
            calories_burned=cal,
            heart_rate_avg=random.randint(70, 130),
            exercise_time=exercise_time,
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_follow_up_plan(db, user: User, p: dict):
    """创建随访计划, 1个active计划"""
    disease_name_map = {
        "hypertension": "高血压",
        "diabetes": "糖尿病",
        "chd": "冠心病",
        "copd": "慢阻肺",
    }
    primary_disease = p["diseases"][0]
    disease_label = disease_name_map.get(primary_disease, primary_disease)

    freq_map = {
        "low": "quarterly",
        "medium": "monthly",
        "high": "biweekly",
        "critical": "weekly",
    }
    frequency = freq_map.get(p["risk_level"], "monthly")

    next_days = {"weekly": 7, "biweekly": 14, "monthly": 30, "quarterly": 90}
    next_follow = TODAY + timedelta(days=next_days.get(frequency, 30))

    total_visits = random.randint(4, 12)
    completed_visits = random.randint(1, total_visits - 1)

    template = {
        "items": [
            "血压测量", "体重记录", "用药审查", "症状评估",
            "生活方式评价", "实验室检查回顾"
        ]
    }
    if has_disease(p, "diabetes"):
        template["items"].append("血糖监测回顾")
        template["items"].append("足部检查")

    plan = FollowUpPlan(
        user_id=user.id,
        plan_name=f"{disease_label}慢病管理随访计划",
        disease_type=primary_disease,
        frequency=frequency,
        risk_level=p["risk_level"],
        next_follow_date=next_follow,
        total_visits=total_visits,
        completed_visits=completed_visits,
        status="active",
        template=template,
    )
    db.add(plan)
    db.flush()
    return plan


def create_follow_up_records(db, user: User, plan: FollowUpPlan, p: dict):
    """创建随访记录, 1-2条"""
    count = random.randint(1, 2)
    records = []

    for i in range(count):
        day_offset = random.randint(14, 60)
        visit_date = NOW - timedelta(days=day_offset)
        visit_date = visit_date.replace(hour=random.randint(9, 16), minute=0, second=0, microsecond=0)

        vital_signs = {
            "systolic": random.randint(115, 160),
            "diastolic": random.randint(70, 100),
            "heart_rate": random.randint(62, 90),
            "weight": round(random.uniform(55, 85), 1),
        }
        if has_disease(p, "diabetes"):
            vital_signs["fasting_glucose"] = round(random.uniform(5.5, 9.0), 1)

        symptoms = random.sample(
            ["无明显不适", "偶有头晕", "偶有乏力", "睡眠一般",
             "食欲可", "活动后气短", "下肢轻度水肿"],
            k=random.randint(1, 3)
        )

        lifestyle = {
            "diet": random.choice(["控制较好", "偶有不规律", "基本规律"]),
            "exercise": random.choice(["规律运动", "运动不足", "偶尔运动"]),
            "sleep": random.choice(["良好", "一般", "失眠偶发"]),
            "smoking": random.choice(["不吸烟", "已戒烟", "少量"]),
        }

        medication_review = {
            "adherence": random.choice(["良好", "一般", "偶有漏服"]),
            "side_effects": random.choice(["无", "轻微胃肠不适", "无明显不良反应"]),
        }

        assessment = random.choice(["good", "fair", "poor"])

        next_date = (visit_date + timedelta(days=random.randint(14, 60))).date()

        record = FollowUpRecord(
            plan_id=plan.id,
            user_id=user.id,
            visit_date=visit_date,
            visit_type="scheduled",
            visitor=plan.plan_name.split("随访")[0] + "管理医师",
            vital_signs=vital_signs,
            symptoms=symptoms,
            lifestyle=lifestyle,
            medication_review=medication_review,
            assessment=assessment,
            ai_suggestion=None,
            next_follow_date=next_date,
            notes="常规随访，嘱患者继续规律服药、监测指标。",
        )
        db.add(record)
        records.append(record)

    db.flush()
    return records


def create_control_rate_record(db, user: User, p: dict):
    """创建达标率记录, 1条"""
    period_start = TODAY - timedelta(days=30)
    period_end = TODAY

    # 根据risk_level调整达标情况
    risk_score_base = {
        "low": 80, "medium": 65, "high": 50, "critical": 35
    }
    base_score = risk_score_base.get(p["risk_level"], 60)

    glucose_control = None
    bp_control = None

    if has_disease(p, "diabetes"):
        g_rate = round(random.uniform(base_score - 10, min(100, base_score + 15)), 1)
        glucose_control = {
            "fasting_in_range_rate": g_rate,
            "postprandial_in_range_rate": round(g_rate - random.uniform(5, 15), 1),
            "target_fasting": "4.4-7.0 mmol/L",
            "target_postprandial": "<10.0 mmol/L",
        }

    if has_disease(p, "hypertension"):
        bp_rate = round(random.uniform(base_score - 10, min(100, base_score + 15)), 1)
        bp_control = {
            "in_range_rate": bp_rate,
            "target_systolic": "<140 mmHg",
            "target_diastolic": "<90 mmHg",
        }

    # 如果两个都是None (chd/copd)，给一个bp_control做参考
    if glucose_control is None and bp_control is None:
        bp_rate = round(random.uniform(base_score - 5, min(100, base_score + 15)), 1)
        bp_control = {
            "in_range_rate": bp_rate,
            "target_systolic": "<140 mmHg",
            "target_diastolic": "<90 mmHg",
        }

    hba1c = round(random.uniform(5.5, 9.5), 1) if has_disease(p, "diabetes") else None
    med_adherence = round(random.uniform(0.70, 0.98), 2)
    exercise_compliance = round(random.uniform(0.40, 0.90), 2)
    weight_change = round(random.uniform(-2.0, 1.5), 1)
    overall_score = round(random.uniform(base_score - 5, min(100, base_score + 10)), 1)
    trend = random.choice(["improving", "stable", "declining"])

    record = ControlRateRecord(
        user_id=user.id,
        period_type="monthly",
        period_start=period_start,
        period_end=period_end,
        glucose_control=glucose_control,
        bp_control=bp_control,
        hba1c_estimate=hba1c,
        weight_change=weight_change,
        medication_adherence=med_adherence,
        exercise_compliance=exercise_compliance,
        overall_score=overall_score,
        trend=trend,
    )
    db.add(record)
    db.flush()
    return record


def create_devices(db, user: User, p: dict):
    """创建设备绑定"""
    bindings = DEVICE_BINDINGS.get(user.id, [])
    devices = []
    for b in bindings:
        last_sync = NOW - timedelta(hours=random.randint(1, 72))
        bind_time = NOW - timedelta(days=random.randint(30, 180))
        device = Device(
            user_id=user.id,
            device_type=b["device_type"],
            device_name=b["device_name"],
            device_sn=b["device_sn"],
            brand=b["brand"],
            status="bound",
            last_sync_at=last_sync,
            bind_at=bind_time,
        )
        db.add(device)
        devices.append(device)

    if devices:
        db.flush()
    return devices


def create_complications(db, user: User, p: dict):
    """创建并发症记录"""
    comp_data = COMPLICATION_PATIENTS.get(user.id)
    if not comp_data:
        return None

    comp = Complication(
        user_id=user.id,
        complication_type=comp_data["complication_type"],
        name=comp_data["name"],
        diagnosed_date=TODAY - timedelta(days=random.randint(180, 730)),
        severity=comp_data["severity"],
        status=comp_data["status"],
        notes=comp_data["notes"],
    )
    db.add(comp)
    db.flush()
    return comp


# ═════════════════════════ 主函数 ═════════════════════════

def seed():
    """主种子函数"""
    print("Initializing database...")
    init_db()

    db = SessionLocal()

    try:
        # 检查是否已有种子数据 (user count > 1 表示已有种子数据)
        user_count = db.query(User).count()
        if user_count > 1:
            print(f"Seed data already exists ({user_count} users found). Skipping.")
            return

        print(f"Current user count: {user_count}. Proceeding with seed...\n")

        for p in PATIENTS:
            print(f"--- Creating patient: {p['name']} (ID target: {p['id']}) ---")

            # 1. User
            user = create_user(db, p)
            print(f"  User created: id={user.id}, name={user.name}")

            # 2. PatientProfile
            profile = create_patient_profile(db, user, p)
            print(f"  Profile created: risk_level={profile.risk_level}, diseases={profile.diseases}")

            # 3. BloodGlucose
            bg_records = create_blood_glucose_records(db, user, p)
            print(f"  BloodGlucose records: {len(bg_records)}")

            # 4. BloodPressure
            bp_records = create_blood_pressure_records(db, user, p)
            print(f"  BloodPressure records: {len(bp_records)}")

            # 5. Weight
            w_records = create_weight_records(db, user, p)
            print(f"  Weight records: {len(w_records)}")

            # 6. Medications
            meds = create_medications(db, user, p)
            print(f"  Medications: {len(meds)} ({', '.join(m.name for m in meds)})")

            # 7. MedicationLog
            logs = create_medication_logs(db, user, meds)
            print(f"  MedicationLogs: {len(logs)}")

            # 8. DietRecord
            diets = create_diet_records(db, user, p)
            print(f"  DietRecords: {len(diets)}")

            # 9. ExerciseRecord
            exercises = create_exercise_records(db, user, p)
            print(f"  ExerciseRecords: {len(exercises)}")

            # 10. FollowUpPlan
            plan = create_follow_up_plan(db, user, p)
            print(f"  FollowUpPlan: {plan.plan_name}")

            # 11. FollowUpRecord
            fu_records = create_follow_up_records(db, user, plan, p)
            print(f"  FollowUpRecords: {len(fu_records)}")

            # 12. ControlRateRecord
            cr = create_control_rate_record(db, user, p)
            print(f"  ControlRateRecord: score={cr.overall_score}, trend={cr.trend}")

            # 13. Device
            devices = create_devices(db, user, p)
            if devices:
                print(f"  Devices: {len(devices)} ({', '.join(d.device_name for d in devices)})")
            else:
                print(f"  Devices: none")

            # 14. Complication
            comp = create_complications(db, user, p)
            if comp:
                print(f"  Complication: {comp.name} ({comp.severity})")
            else:
                print(f"  Complication: none")

            print()

        db.commit()
        print("=" * 60)
        print("Seed complete! 10 patients created successfully.")
        print("=" * 60)

        # Summary
        print("\nSummary:")
        print(f"  Users:              {db.query(User).count()}")
        print(f"  PatientProfiles:    {db.query(PatientProfile).count()}")
        print(f"  BloodGlucose:       {db.query(BloodGlucose).count()}")
        print(f"  BloodPressure:      {db.query(BloodPressure).count()}")
        print(f"  Weight:             {db.query(Weight).count()}")
        print(f"  Medications:        {db.query(Medication).count()}")
        print(f"  MedicationLogs:     {db.query(MedicationLog).count()}")
        print(f"  DietRecords:        {db.query(DietRecord).count()}")
        print(f"  ExerciseRecords:    {db.query(ExerciseRecord).count()}")
        print(f"  FollowUpPlans:      {db.query(FollowUpPlan).count()}")
        print(f"  FollowUpRecords:    {db.query(FollowUpRecord).count()}")
        print(f"  ControlRateRecords: {db.query(ControlRateRecord).count()}")
        print(f"  Devices:            {db.query(Device).count()}")
        print(f"  Complications:      {db.query(Complication).count()}")

    except Exception as e:
        print(f"\nERROR: Seed failed: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("\nSeed complete!")
