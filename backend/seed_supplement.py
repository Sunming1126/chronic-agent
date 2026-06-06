"""
数据补充脚本 — 填充缺失字段 + 生成门诊/住院/体检/随访工作台数据
"""

import random
from datetime import datetime, timedelta, date

from app.database import SessionLocal, init_db
from app.models.user import User
from app.models.patient_profile import PatientProfile
from app.models.followup_task import FollowUpTaskItem, FollowUpTaskConfig
from app.models.follow_up import FollowUpPlan

random.seed(2026)

NOW = datetime.now()
TODAY = date.today()

# ─────────── 常量 ───────────
INSURANCE_TYPES = ["职工医保", "居民医保", "新农合", "自费", "公费"]
INSURANCE_WEIGHTS = [35, 25, 20, 15, 5]

ADDRESSES = [
    "北京市朝阳区建国路88号",
    "北京市海淀区中关村南大街5号",
    "上海市浦东新区陆家嘴环路1000号",
    "上海市徐汇区漕溪北路398号",
    "广州市天河区天河路385号",
    "广州市越秀区中山三路33号",
    "深圳市南山区科技园路1号",
    "深圳市福田区福华三路",
    "杭州市西湖区文三路478号",
    "杭州市拱墅区莫干山路111号",
    "成都市武侯区人民南路四段",
    "成都市锦江区春熙路步行街",
    "武汉市武昌区武珞路442号",
    "武汉市江汉区解放大道688号",
    "南京市玄武区中山路321号",
    "南京市鼓楼区汉中路140号",
    "重庆市渝中区解放碑民族路",
    "重庆市江北区观音桥步行街",
    "西安市雁塔区小寨西路",
    "天津市和平区南京路189号",
    "长沙市芙蓉区五一大道389号",
    "郑州市金水区花园路39号",
    "合肥市蜀山区长江西路130号",
    "济南市历下区泺源大街150号",
    "昆明市官渡区春城路62号",
    "福州市鼓楼区五四路210号",
    "沈阳市沈河区青年大街158号",
    "哈尔滨市道里区中央大街",
    "南昌市西湖区广场南路205号",
    "贵阳市云岩区中华北路242号",
]

MANAGEMENT_LEVELS = ["一级", "二级", "三级"]

FOLLOW_TYPES = ["电话随访", "上门随访", "在线随访", "门诊复查"]
PRIORITIES = ["高", "中", "低"]
PRIORITY_WEIGHTS = [20, 50, 30]

TIMES = ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:00",
         "14:00", "14:30", "15:00", "15:30", "16:00", "16:30"]

DOCTORS = ["李华医生", "王建国医生", "张敏医生", "刘红医生", "陈伟医生",
           "赵云医生", "孙丽医生", "周国庆医生"]


def generate_id_card(gender: str, age: int) -> str:
    """生成模拟身份证号"""
    area_codes = ["110101", "310101", "440106", "510104", "330102",
                  "420111", "320102", "500103", "610113", "120101"]
    area = random.choice(area_codes)
    birth_year = 2026 - age
    birth_month = random.randint(1, 12)
    birth_day = random.randint(1, 28)
    birth_str = f"{birth_year}{birth_month:02d}{birth_day:02d}"
    seq = random.randint(10, 99)
    gender_digit = random.choice([1, 3, 5, 7, 9]) if gender in ("M", "男") else random.choice([0, 2, 4, 6, 8])
    check = random.choice("0123456789X")
    return f"{area}{birth_str}{seq}{gender_digit}{check}"


def seed_supplement():
    init_db()
    db = SessionLocal()

    try:
        # ═══════════════════════════════════════════
        # 1. 给所有患者分配 patient_source
        # ═══════════════════════════════════════════
        patients = db.query(User).filter(
            User.disease_type.isnot(None),
            User.patient_source.is_(None)
        ).all()

        print(f"[1] 需要分配 patient_source 的患者: {len(patients)}")

        sources = ["outpatient", "inpatient", "exam"]
        source_weights = [50, 30, 20]  # 门诊多，体检少

        for p in patients:
            p.patient_source = random.choices(sources, weights=source_weights, k=1)[0]
        db.flush()

        counts = {}
        for s in sources:
            counts[s] = sum(1 for p in patients if p.patient_source == s)
        print(f"  分配结果: {counts}")

        # ═══════════════════════════════════════════
        # 2. 补充 PatientProfile 缺失字段
        # ═══════════════════════════════════════════
        profiles = db.query(PatientProfile).all()
        print(f"\n[2] 补充 PatientProfile 字段: {len(profiles)} 条")

        for prof in profiles:
            user = db.query(User).filter(User.id == prof.user_id).first()
            if not user:
                continue

            if not prof.id_card_no:
                prof.id_card_no = generate_id_card(user.gender or "M", user.age or 50)

            if not prof.insurance_type:
                prof.insurance_type = random.choices(INSURANCE_TYPES, weights=INSURANCE_WEIGHTS, k=1)[0]

            if not prof.home_address:
                prof.home_address = random.choice(ADDRESSES) + str(random.randint(1, 30)) + "栋" + str(random.randint(1, 6)) + "0" + str(random.randint(1, 9)) + "室"

            if not prof.management_level:
                risk = prof.risk_level or "medium"
                level_map = {"low": "一级", "medium": "二级", "high": "三级", "critical": "三级"}
                prof.management_level = level_map.get(risk, "二级")

            if not prof.next_followup_date:
                prof.next_followup_date = TODAY + timedelta(days=random.randint(-5, 30))

            if not prof.managing_institution:
                prof.managing_institution = random.choice([
                    "市第一人民医院", "市中心医院", "社区卫生服务中心",
                    "市第二人民医院", "区人民医院", "中医院",
                ])

            if not prof.enrollment_date:
                prof.enrollment_date = TODAY - timedelta(days=random.randint(30, 365 * 3))

        db.flush()
        print("  已补充: id_card_no, insurance_type, home_address, management_level, next_followup_date, managing_institution, enrollment_date")

        # ═══════════════════════════════════════════
        # 3. 更新现有 FollowUpTaskItem 的 patient_source
        # ═══════════════════════════════════════════
        tasks = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.patient_source.is_(None)).all()
        print(f"\n[3] 更新 FollowUpTaskItem patient_source: {len(tasks)} 条")

        for task in tasks:
            user = db.query(User).filter(User.id == task.patient_id).first()
            if user:
                task.patient_source = user.patient_source
        db.flush()

        # ═══════════════════════════════════════════
        # 4. 生成更多随访任务（覆盖今天和未来7天）
        # ═══════════════════════════════════════════
        all_patients = db.query(User).filter(User.disease_type.isnot(None)).all()
        # 从中选取30个不同患者生成新任务
        sample_patients = random.sample(all_patients, min(40, len(all_patients)))

        # 获取已有计划
        plans = db.query(FollowUpPlan).filter(FollowUpPlan.status == "active").all()
        plan_map = {p.user_id: p for p in plans}

        new_task_count = 0
        print(f"\n[4] 生成新随访任务...")

        for p in sample_patients:
            # 为每个患者生成1-2个任务
            num_tasks = random.randint(1, 2)
            for _ in range(num_tasks):
                day_offset = random.randint(-2, 7)  # 从前天到未来7天
                sched_date = TODAY + timedelta(days=day_offset)

                # 过去的日期部分标记为已逾期
                if day_offset < 0:
                    status = random.choice(["待处理", "已逾期"])
                elif day_offset == 0:
                    status = "待处理"
                else:
                    status = "待处理"

                plan = plan_map.get(p.id)

                task = FollowUpTaskItem(
                    config_id=random.randint(1, 8) if db.query(FollowUpTaskConfig).count() >= 8 else None,
                    patient_id=p.id,
                    patient_name=p.name,
                    assignee_id=1,
                    assignee_name=random.choice(DOCTORS),
                    scheduled_date=sched_date,
                    scheduled_time=random.choice(TIMES),
                    priority=random.choices(PRIORITIES, weights=PRIORITY_WEIGHTS, k=1)[0],
                    status=status,
                    follow_type=random.choice(FOLLOW_TYPES),
                    plan_id=plan.id if plan else None,
                    patient_source=p.patient_source,
                )
                db.add(task)
                new_task_count += 1

        db.flush()
        print(f"  新增任务: {new_task_count} 条")

        # ═══════════════════════════════════════════
        # 5. 给没有 PatientProfile 的患者创建档案
        # ═══════════════════════════════════════════
        patients_no_profile = db.query(User).filter(
            User.disease_type.isnot(None),
        ).outerjoin(PatientProfile, PatientProfile.user_id == User.id).filter(
            PatientProfile.id.is_(None)
        ).all()

        print(f"\n[5] 缺少档案的患者: {len(patients_no_profile)}")

        for p in patients_no_profile:
            risk = random.choice(["low", "medium", "high"])
            level_map = {"low": "一级", "medium": "二级", "high": "三级"}
            prof = PatientProfile(
                user_id=p.id,
                diseases=[p.disease_type.value] if p.disease_type else [],
                risk_level=risk,
                management_level=level_map[risk],
                id_card_no=generate_id_card(p.gender or "M", p.age or 50),
                insurance_type=random.choices(INSURANCE_TYPES, weights=INSURANCE_WEIGHTS, k=1)[0],
                home_address=random.choice(ADDRESSES) + str(random.randint(1, 30)) + "栋" + str(random.randint(1, 6)) + "0" + str(random.randint(1, 9)) + "室",
                next_followup_date=TODAY + timedelta(days=random.randint(-5, 30)),
                managing_institution=random.choice([
                    "市第一人民医院", "市中心医院", "社区卫生服务中心",
                    "市第二人民医院", "区人民医院", "中医院",
                ]),
                enrollment_date=TODAY - timedelta(days=random.randint(30, 365 * 3)),
                managing_doctor=random.choice(DOCTORS),
                completed_steps=random.sample(range(1, 9), random.randint(3, 7)),
            )
            db.add(prof)

        db.flush()
        if patients_no_profile:
            print(f"  已创建 {len(patients_no_profile)} 条档案")

        # ═══════════════════════════════════════════
        # 6. 给没有随访计划的患者创建计划
        # ═══════════════════════════════════════════
        patients_no_plan = db.query(User).filter(
            User.disease_type.isnot(None),
        ).outerjoin(FollowUpPlan, FollowUpPlan.user_id == User.id).filter(
            FollowUpPlan.id.is_(None)
        ).limit(50).all()

        print(f"\n[6] 缺少随访计划的患者(取前50): {len(patients_no_plan)}")

        disease_name_map = {
            "hypertension": "高血压", "diabetes": "糖尿病", "both": "合并病种",
        }

        for p in patients_no_plan:
            dt = p.disease_type.value if p.disease_type else "hypertension"
            label = disease_name_map.get(dt, dt)
            freq = random.choice(["weekly", "biweekly", "monthly", "quarterly"])
            freq_days = {"weekly": 7, "biweekly": 14, "monthly": 30, "quarterly": 90}
            total = random.randint(4, 12)
            completed = random.randint(0, total - 1)

            plan = FollowUpPlan(
                user_id=p.id,
                plan_name=f"{label}慢病管理随访计划",
                disease_type=dt,
                frequency=freq,
                risk_level=random.choice(["low", "medium", "high"]),
                next_follow_date=TODAY + timedelta(days=freq_days.get(freq, 30)),
                total_visits=total,
                completed_visits=completed,
                status="active",
                template={"items": ["血压测量", "体重记录", "用药审查", "症状评估", "生活方式评价"]},
            )
            db.add(plan)

        db.flush()
        if patients_no_plan:
            print(f"  已创建 {len(patients_no_plan)} 条计划")

        # ═══════════════════════════════════════════
        # 提交
        # ═══════════════════════════════════════════
        db.commit()
        print("\n" + "=" * 50)
        print("数据补充完成!")
        print("=" * 50)

        # 最终统计
        print(f"\n最终统计:")
        print(f"  门诊患者: {db.query(User).filter(User.patient_source == 'outpatient').count()}")
        print(f"  住院患者: {db.query(User).filter(User.patient_source == 'inpatient').count()}")
        print(f"  体检患者: {db.query(User).filter(User.patient_source == 'exam').count()}")
        print(f"  待处理任务: {db.query(FollowUpTaskItem).filter(FollowUpTaskItem.status == '待处理').count()}")
        print(f"  已逾期任务: {db.query(FollowUpTaskItem).filter(FollowUpTaskItem.status == '已逾期').count()}")
        print(f"  患者档案: {db.query(PatientProfile).count()}")
        print(f"  随访计划: {db.query(FollowUpPlan).count()}")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_supplement()
