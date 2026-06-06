"""为有随访任务的患者补充近期健康监测数据（血糖、血压）和用药记录
使用 raw SQL 插入健康数据以避免 SQLAlchemy 多态继承问题"""

import sys, os, random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from app.database.base import SessionLocal
from app.models.followup_task import FollowUpTaskItem
from app.models.user import User
from app.models.medication import Medication
from sqlalchemy import text

HYPERTENSION_MEDS = [
    ("氨氯地平", "5mg", "每日一次", "降血压"),
    ("缬沙坦", "80mg", "每日一次", "降血压"),
    ("硝苯地平缓释片", "30mg", "每日一次", "降血压"),
    ("厄贝沙坦", "150mg", "每日一次", "降血压"),
    ("美托洛尔", "25mg", "每日两次", "降血压/控制心率"),
    ("氢氯噻嗪", "12.5mg", "每日一次", "利尿降压"),
]

DIABETES_MEDS = [
    ("二甲双胍", "500mg", "每日两次", "降血糖"),
    ("格列美脲", "2mg", "每日一次", "降血糖"),
    ("阿卡波糖", "50mg", "每日三次", "降餐后血糖"),
    ("西格列汀", "100mg", "每日一次", "降血糖"),
    ("达格列净", "10mg", "每日一次", "SGLT2抑制剂"),
    ("甘精胰岛素", "18U", "每晚一次", "基础胰岛素"),
]

COMMON_MEDS = [
    ("阿司匹林", "100mg", "每日一次", "抗血小板"),
    ("阿托伐他汀", "20mg", "每晚一次", "降血脂"),
]


def seed():
    db = SessionLocal()
    now = datetime.now()

    task_patient_ids = [
        r[0] for r in db.query(FollowUpTaskItem.patient_id).distinct().all()
    ]
    print(f"有随访任务的患者: {len(task_patient_ids)}")

    created_health = 0
    created_meds = 0

    for pid in task_patient_ids:
        user = db.query(User).filter(User.id == pid).first()
        if not user:
            continue

        disease = user.disease_type.value if user.disease_type else "hypertension"

        # --- 健康数据: raw SQL 插入 ---
        existing = db.execute(text(
            "SELECT count(*) FROM health_data WHERE user_id = :uid AND measured_at >= :since"
        ), {"uid": pid, "since": now - timedelta(days=7)}).scalar()

        if existing < 3:
            for day_offset in range(7):
                hour = random.randint(6, 10)
                dt = now - timedelta(days=day_offset, hours=hour)

                # 血压
                res = db.execute(text(
                    "INSERT INTO health_data (user_id, data_type, measured_at, created_at) "
                    "VALUES (:uid, 'blood_pressure', :dt, :dt) RETURNING id"
                ), {"uid": pid, "dt": dt})
                hd_id = res.scalar()
                systolic = random.randint(120, 165)
                diastolic = random.randint(70, 100)
                hr = random.randint(60, 95)
                db.execute(text(
                    "INSERT INTO blood_pressure (id, systolic, diastolic, heart_rate) VALUES (:id, :s, :d, :h)"
                ), {"id": hd_id, "s": systolic, "d": diastolic, "h": hr})
                created_health += 1

                # 血糖
                if disease in ("diabetes", "both"):
                    dt2 = dt + timedelta(minutes=30)
                    res2 = db.execute(text(
                        "INSERT INTO health_data (user_id, data_type, measured_at, created_at) "
                        "VALUES (:uid, 'blood_glucose', :dt, :dt) RETURNING id"
                    ), {"uid": pid, "dt": dt2})
                    hd_id2 = res2.scalar()
                    glucose = round(random.uniform(5.0, 12.0), 1)
                    mt = random.choice(["FASTING", "BEFORE_MEAL", "AFTER_MEAL"])
                    db.execute(text(
                        "INSERT INTO blood_glucose (id, value, measurement_type) VALUES (:id, :v, CAST(:mt AS measurementtype))"
                    ), {"id": hd_id2, "v": glucose, "mt": mt})
                    created_health += 1

        # --- 用药记录 ---
        existing_meds = db.query(Medication).filter(
            Medication.user_id == pid, Medication.is_active == True
        ).count()

        if existing_meds == 0:
            med_pool = list(COMMON_MEDS)
            if disease in ("hypertension", "both"):
                med_pool += random.sample(HYPERTENSION_MEDS, k=min(2, len(HYPERTENSION_MEDS)))
            if disease in ("diabetes", "both"):
                med_pool += random.sample(DIABETES_MEDS, k=min(2, len(DIABETES_MEDS)))

            selected = random.sample(med_pool, k=min(random.randint(2, 4), len(med_pool)))
            start_date = (now - timedelta(days=random.randint(30, 180))).date()

            for name, dosage, freq, purpose in selected:
                db.add(Medication(
                    user_id=pid, name=name, dosage=dosage,
                    frequency=freq, purpose=purpose,
                    start_date=start_date, is_active=True,
                ))
                created_meds += 1

    db.commit()
    db.close()
    print(f"完成: 新增 {created_health} 条健康数据, {created_meds} 条用药记录")


if __name__ == "__main__":
    seed()
