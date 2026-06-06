"""初始化数据库并添加示例数据"""

from datetime import datetime, timedelta, date
import random
from app.database import SessionLocal, init_db
from app.models import (
    User, BloodGlucose, BloodPressure, Weight, Reminder,
    Medication, MedicationLog, DietRecord, ExerciseRecord, HealthGoal,
)
from app.models.user import DiseaseType
from app.models.health_data import MeasurementType
from app.models.reminder import ReminderType


def create_sample_data():
    """创建示例数据"""
    db = SessionLocal()

    try:
        # 创建示例用户
        user = User(
            username="zhangsan",
            name="张三",
            age=55,
            gender="男",
            height=170,
            disease_type=DiseaseType.BOTH,
            diagnosis_date=datetime.now() - timedelta(days=365*2),
            phone="13800138000",
            email="zhangsan@example.com"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        print(f"✅ 创建用户: {user.name} (ID: {user.id})")

        # ========== 血糖数据（最近7天）==========
        measurement_types = [
            MeasurementType.FASTING,
            MeasurementType.AFTER_MEAL,
            MeasurementType.BEFORE_SLEEP
        ]

        for i in range(21):  # 7天 x 3次
            day_offset = i // 3
            type_index = i % 3

            measured_time = datetime.now() - timedelta(days=day_offset)

            if measurement_types[type_index] == MeasurementType.FASTING:
                measured_time = measured_time.replace(hour=7, minute=0)
                value = round(random.uniform(5.8, 7.2), 1)
            elif measurement_types[type_index] == MeasurementType.AFTER_MEAL:
                measured_time = measured_time.replace(hour=13, minute=30)
                value = round(random.uniform(7.5, 9.5), 1)
            else:
                measured_time = measured_time.replace(hour=21, minute=30)
                value = round(random.uniform(6.5, 8.5), 1)

            glucose = BloodGlucose(
                user_id=user.id,
                value=value,
                measurement_type=measurement_types[type_index],
                measured_at=measured_time
            )
            db.add(glucose)

        print("✅ 创建血糖数据: 21条")

        # ========== 血压数据（最近7天，每天2次）==========
        for i in range(14):
            day_offset = i // 2
            is_morning = i % 2 == 0

            measured_time = datetime.now() - timedelta(days=day_offset)
            measured_time = measured_time.replace(
                hour=7 if is_morning else 19,
                minute=0
            )

            systolic = random.randint(120, 140)
            diastolic = random.randint(75, 90)
            heart_rate = random.randint(65, 85)

            pressure = BloodPressure(
                user_id=user.id,
                systolic=systolic,
                diastolic=diastolic,
                heart_rate=heart_rate,
                measured_at=measured_time
            )
            db.add(pressure)

        print("✅ 创建血压数据: 14条")

        # ========== 体重数据（最近7天）==========
        base_weight = 72.5
        for i in range(7):
            measured_time = datetime.now() - timedelta(days=i)
            measured_time = measured_time.replace(hour=7, minute=30)

            weight_value = round(base_weight + random.uniform(-0.5, 0.5), 1)
            bmi = round(weight_value / (1.70 ** 2), 1)

            weight = Weight(
                user_id=user.id,
                value=weight_value,
                bmi=bmi,
                measured_at=measured_time
            )
            db.add(weight)

        print("✅ 创建体重数据: 7条")

        # ========== 提醒 ==========
        reminders_data = [
            {"type": ReminderType.MEASUREMENT, "title": "早餐后血糖测量", "content": "请在早餐后2小时测量血糖", "hour": 9, "minute": 0},
            {"type": ReminderType.MEDICATION, "title": "服用降压药", "content": "请按时服用降压药", "hour": 8, "minute": 0},
            {"type": ReminderType.EXERCISE, "title": "午餐后散步", "content": "建议散步30分钟", "hour": 13, "minute": 0},
            {"type": ReminderType.MEASUREMENT, "title": "晚餐后血糖测量", "content": "请在晚餐后2小时测量血糖", "hour": 19, "minute": 30},
        ]

        for reminder_data in reminders_data:
            remind_time = datetime.now().replace(
                hour=reminder_data["hour"], minute=reminder_data["minute"],
                second=0, microsecond=0
            )
            if remind_time < datetime.now():
                remind_time += timedelta(days=1)

            reminder = Reminder(
                user_id=user.id,
                reminder_type=reminder_data["type"],
                title=reminder_data["title"],
                content=reminder_data["content"],
                remind_at=remind_time,
                is_recurring=True,
                recurrence_pattern="daily"
            )
            db.add(reminder)

        print("✅ 创建提醒: 4条")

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
        print("✅ 创建药物: 3种")

        # ========== 服药打卡记录（最近7天）==========
        log_count = 0
        for day in range(7):
            for med in meds:
                for slot in (med.time_slots or []):
                    h, m = map(int, slot.split(":"))
                    sched_time = (datetime.now() - timedelta(days=day)).replace(hour=h, minute=m, second=0)

                    # 90%概率已服，5%漏服，5%跳过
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
                    hour=hour, minute=30, second=0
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
            if random.random() < 0.7:  # 70%的天有运动
                etype = random.choice(exercise_types)
                duration = random.choice([20, 30, 40, 45, 60])
                intensity = random.choice(["low", "medium", "high"])
                cal = round(cal_rates.get(etype, 5.0) * duration, 1)

                etime = (datetime.now() - timedelta(days=day)).replace(
                    hour=random.choice([7, 14, 17]), minute=0, second=0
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
            {
                "category": "blood_glucose",
                "title": "空腹血糖控制在7.0以下",
                "target_value": "<7.0",
                "current_value": "6.8",
                "unit": "mmol/L",
                "progress": 75,
            },
            {
                "category": "blood_pressure",
                "title": "血压控制在130/85以下",
                "target_value": "<130/85",
                "current_value": "128/82",
                "unit": "mmHg",
                "progress": 80,
            },
            {
                "category": "exercise",
                "title": "每周运动150分钟",
                "target_value": ">=150",
                "current_value": "120",
                "unit": "分钟/周",
                "progress": 60,
            },
            {
                "category": "weight",
                "title": "体重降到70kg",
                "target_value": "<=70",
                "current_value": "72.5",
                "unit": "kg",
                "progress": 40,
            },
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
        print("\n🎉 示例数据创建完成！")
        print(f"\n📝 测试账号信息：")
        print(f"   用户ID: {user.id}")
        print(f"   用户名: {user.username}")
        print(f"   姓名: {user.name}")
        print(f"   疾病类型: 糖尿病+高血压")

    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    print("🚀 开始初始化数据库...")
    init_db()
    print("✅ 数据库初始化完成\n")

    print("📦 创建示例数据...")
    create_sample_data()
