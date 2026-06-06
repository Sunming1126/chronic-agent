"""安全迁移脚本：只创建新表 + 为现有用户插入新模块示例数据（不影响旧数据）"""

from datetime import datetime, timedelta, date
import random
from app.database.base import engine, Base, SessionLocal
from app.models import (
    User, Medication, MedicationLog, DietRecord, ExerciseRecord, HealthGoal,
)


def create_new_tables():
    """只创建不存在的新表（不影响旧表）"""
    # create_all 只会创建不存在的表，已有表不会被修改
    from app.models import (
        Medication, MedicationLog, DietRecord, ExerciseRecord,
        HealthReport, HealthGoal,
    )
    Base.metadata.create_all(bind=engine)
    print("✅ 新表创建完成（已有表不受影响）")


def add_sample_data_for_existing_user():
    """为已有用户补充新模块的示例数据"""
    db = SessionLocal()

    try:
        # 查找已有用户
        user = db.query(User).first()
        if not user:
            print("❌ 没有找到已有用户，请先运行 init_db.py")
            return

        print(f"📌 为用户 {user.name}(ID:{user.id}) 补充数据...")

        # ========== 检查是否已有数据（避免重复插入）==========
        existing_meds = db.query(Medication).filter(Medication.user_id == user.id).count()
        if existing_meds > 0:
            print("⚠️ 该用户已有药物数据，跳过示例数据插入")
            return

        # ========== 用药数据 ==========
        medications_data = [
            {
                "name": "二甲双胍",
                "dosage": "500mg",
                "frequency": "每日两次",
                "time_slots": ["08:00", "20:00"],
                "purpose": "降血糖",
                "side_effects": "可能引起胃肠不适"
            },
            {
                "name": "缬沙坦",
                "dosage": "80mg",
                "frequency": "每日一次",
                "time_slots": ["08:00"],
                "purpose": "降血压",
                "side_effects": "可能引起头晕"
            },
            {
                "name": "阿托伐他汀",
                "dosage": "20mg",
                "frequency": "每日一次",
                "time_slots": ["21:00"],
                "purpose": "降血脂",
                "side_effects": "可能引起肌肉酸痛"
            },
        ]

        meds = []
        for med_data in medications_data:
            med = Medication(
                user_id=user.id,
                name=med_data["name"],
                dosage=med_data["dosage"],
                frequency=med_data["frequency"],
                time_slots=med_data["time_slots"],
                purpose=med_data["purpose"],
                start_date=date.today() - timedelta(days=180),
                side_effects=med_data["side_effects"],
                is_active=True,
            )
            db.add(med)
            meds.append(med)

        db.flush()
        print(f"✅ 创建药物: {len(meds)}种")

        # ========== 服药打卡记录（最近7天）==========
        log_count = 0
        for day in range(7):
            for med in meds:
                for slot in (med.time_slots or []):
                    h, m = map(int, slot.split(":"))
                    sched_time = (datetime.now() - timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)

                    r = random.random()
                    if r < 0.90:
                        status = "taken"
                        taken_time = sched_time + timedelta(minutes=random.randint(0, 15))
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
                    log_count += 1

        print(f"✅ 创建服药记录: {log_count}条")

        # ========== 饮食记录（最近7天）==========
        meal_templates = {
            "breakfast": [
                {"name": "全麦面包", "amount": "2片", "calories": 140, "carbs": 26, "protein": 5, "fat": 2},
                {"name": "鸡蛋", "amount": "1个", "calories": 75, "carbs": 1, "protein": 6, "fat": 5},
                {"name": "牛奶", "amount": "250ml", "calories": 150, "carbs": 12, "protein": 8, "fat": 8},
            ],
            "lunch": [
                {"name": "杂粮饭", "amount": "150g", "calories": 170, "carbs": 36, "protein": 4, "fat": 1},
                {"name": "清蒸鱼", "amount": "100g", "calories": 120, "carbs": 0, "protein": 22, "fat": 3},
                {"name": "炒青菜", "amount": "200g", "calories": 60, "carbs": 5, "protein": 3, "fat": 3},
            ],
            "dinner": [
                {"name": "小米粥", "amount": "300ml", "calories": 90, "carbs": 18, "protein": 2, "fat": 1},
                {"name": "豆腐", "amount": "100g", "calories": 80, "carbs": 2, "protein": 8, "fat": 5},
                {"name": "蔬菜沙拉", "amount": "150g", "calories": 45, "carbs": 8, "protein": 2, "fat": 1},
            ],
        }

        diet_count = 0
        for day in range(7):
            for meal_type, items in meal_templates.items():
                hour = {"breakfast": 7, "lunch": 12, "dinner": 18}[meal_type]
                meal_time = (datetime.now() - timedelta(days=day)).replace(
                    hour=hour, minute=30, second=0, microsecond=0
                )
                total_cal = sum(i["calories"] for i in items)
                total_carbs = sum(i.get("carbs", 0) for i in items)
                total_prot = sum(i.get("protein", 0) for i in items)
                total_fat = sum(i.get("fat", 0) for i in items)

                record = DietRecord(
                    user_id=user.id,
                    meal_type=meal_type,
                    food_items=items,
                    total_calories=total_cal,
                    total_carbs=total_carbs,
                    total_protein=total_prot,
                    total_fat=total_fat,
                    total_sodium=random.randint(400, 800),
                    meal_time=meal_time,
                )
                db.add(record)
                diet_count += 1

        print(f"✅ 创建饮食记录: {diet_count}条")

        # ========== 运动记录（最近7天）==========
        exercise_types = ["walking", "jogging", "tai_chi", "swimming", "cycling"]
        cal_rates = {"walking": 4.0, "jogging": 8.0, "swimming": 7.0, "cycling": 6.0, "tai_chi": 3.5}

        exercise_count = 0
        for day in range(7):
            if random.random() < 0.7:
                etype = random.choice(exercise_types)
                duration = random.choice([20, 30, 40, 45, 60])
                intensity = random.choice(["low", "medium", "high"])
                cal = round(cal_rates.get(etype, 5.0) * duration, 1)

                etime = (datetime.now() - timedelta(days=day)).replace(
                    hour=random.choice([7, 14, 17]), minute=0, second=0, microsecond=0
                )

                record = ExerciseRecord(
                    user_id=user.id,
                    exercise_type=etype,
                    duration=duration,
                    intensity=intensity,
                    calories_burned=cal,
                    blood_glucose_before=round(random.uniform(6.0, 8.0), 1),
                    blood_glucose_after=round(random.uniform(5.0, 7.0), 1),
                    exercise_time=etime,
                )
                db.add(record)
                exercise_count += 1

        print(f"✅ 创建运动记录: {exercise_count}条")

        # ========== 健康目标 ==========
        goals_data = [
            {"category": "blood_glucose", "title": "空腹血糖控制在7.0以下", "target_value": "<7.0", "current_value": "6.8", "unit": "mmol/L", "progress": 75},
            {"category": "blood_pressure", "title": "血压控制在130/85以下", "target_value": "<130/85", "current_value": "128/82", "unit": "mmHg", "progress": 80},
            {"category": "exercise", "title": "每周运动150分钟", "target_value": ">=150", "current_value": "120", "unit": "分钟/周", "progress": 60},
            {"category": "weight", "title": "体重降到70kg", "target_value": "<=70", "current_value": "72.5", "unit": "kg", "progress": 40},
        ]

        for gdata in goals_data:
            goal = HealthGoal(
                user_id=user.id,
                category=gdata["category"],
                title=gdata["title"],
                target_value=gdata["target_value"],
                current_value=gdata["current_value"],
                unit=gdata["unit"],
                start_date=date.today() - timedelta(days=30),
                target_date=date.today() + timedelta(days=60),
                status="active",
                progress=gdata["progress"],
            )
            db.add(goal)

        print("✅ 创建健康目标: 4个")

        db.commit()
        print("\n🎉 所有示例数据插入完成！旧数据完好无损。")

    except Exception as e:
        print(f"❌ 插入失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 开始安全迁移（只建新表，保留旧数据）")
    print("=" * 50)

    print("\n📦 第一步：创建新表...")
    create_new_tables()

    print("\n📦 第二步：插入示例数据...")
    add_sample_data_for_existing_user()

    print("\n✅ 迁移完成！请重启后端服务。")
