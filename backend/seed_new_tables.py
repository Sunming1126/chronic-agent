"""
为新建的业务表填充种子数据
运行: cd backend && python seed_new_tables.py
"""

import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime, timedelta, date
from app.database.base import SessionLocal, init_db
import csv
from app.models import (
    User,
    PushRecord, PushTemplate, PushRule,
    DietPlan, ExercisePrescription,
    MentalAssessment, MentalArticle, MentalIntervention,
    FollowUpTaskConfig, FollowUpTaskItem,
    CallLog, KeyPopulationRecord, MedicalEmployee,
)

def seed():
    init_db()
    db = SessionLocal()

    # 获取前20个用户做种子关联
    users = db.query(User).limit(20).all()
    if not users:
        print("没有用户数据，请先运行 migrate_oracle.py")
        return
    user_ids = [u.id for u in users]
    user_map = {u.id: u.name for u in users}
    today = date.today()

    # ============ 推送模板 ============
    if db.query(PushTemplate).count() == 0:
        templates = [
            PushTemplate(name="血糖监测提醒", type="监测提醒", content="尊敬的{姓名}，请于{时间}进行{监测类型}监测，保持良好的自我管理习惯。", used_count=456),
            PushTemplate(name="用药提醒模板", type="用药提醒", content="温馨提示：请于{时间}服用{药物名称}{剂量}，按时用药是控制病情的关键。", used_count=892),
            PushTemplate(name="随访通知模板", type="随访通知", content="{姓名}您好，您的{随访类型}随访安排在{日期}，请准时到{地点}。", used_count=234),
            PushTemplate(name="预警通知模板", type="预警通知", content="健康预警：您的{指标名称}连续{天数}天{状态}，建议{建议内容}。如有不适请及时就医。", used_count=167),
            PushTemplate(name="健康教育推送", type="健康教育", content="健康知识：{文章标题}。点击查看详情了解更多健康管理知识。", used_count=345),
            PushTemplate(name="节日关怀模板", type="关怀问候", content="{姓名}您好，{节日}快乐！温馨提醒：节日期间也要注意饮食控制和按时用药哦。", used_count=89),
        ]
        db.add_all(templates)
        db.flush()
        print(f"  -> 创建 {len(templates)} 个推送模板")

    # ============ 推送规则 ============
    if db.query(PushRule).count() == 0:
        rules = [
            PushRule(name="血糖异常预警", trigger_condition="空腹血糖 > 10 mmol/L 或 < 3.9 mmol/L", template_name="预警通知模板", channel="APP", enabled=True, trigger_count=56),
            PushRule(name="血压异常预警", trigger_condition="收缩压 > 160 mmHg 或 舒张压 > 100 mmHg", template_name="预警通知模板", channel="微信", enabled=True, trigger_count=34),
            PushRule(name="用药提醒(早)", trigger_condition="每日 07:30", template_name="用药提醒模板", channel="APP", enabled=True, trigger_count=1250),
            PushRule(name="用药提醒(晚)", trigger_condition="每日 19:30", template_name="用药提醒模板", channel="APP", enabled=True, trigger_count=1180),
            PushRule(name="随访前提醒", trigger_condition="随访日期前3天", template_name="随访通知模板", channel="短信", enabled=True, trigger_count=89),
            PushRule(name="监测数据缺失", trigger_condition="连续3天未上传血糖数据", template_name="血糖监测提醒", channel="微信", enabled=False, trigger_count=23),
            PushRule(name="健康教育周推", trigger_condition="每周一 09:00", template_name="健康教育推送", channel="微信", enabled=True, trigger_count=45),
            PushRule(name="生日关怀", trigger_condition="患者生日当天 08:00", template_name="节日关怀模板", channel="微信", enabled=True, trigger_count=12),
        ]
        db.add_all(rules)
        db.flush()
        print(f"  -> 创建 {len(rules)} 条推送规则")

    # ============ 推送记录 ============
    if db.query(PushRecord).count() == 0:
        now = datetime.now()
        contents = [
            ("您的血糖监测提醒：请于今日14:00进行餐后血糖监测", "微信", "成功"),
            ("用药提醒：请按时服用二甲双胍500mg", "APP", "成功"),
            ("随访提醒：您的季度随访将于3月5日进行，请准时到院", "短信", "成功"),
            ("健康教育：高血压患者饮食注意事项", "微信", "失败"),
            ("预警通知：您的血压连续3天偏高，建议就医检查", "APP", "成功"),
            ("运动建议：根据您的健康状况，建议每日步行30分钟", "微信", "成功"),
            ("复查提醒：您的糖化血红蛋白检查已逾期，请尽快安排", "短信", "待发送"),
            ("饮食指导：今日推荐食谱 - 低盐低脂餐食方案", "APP", "成功"),
            ("运动数据反馈：昨日步数8500步，已达标", "微信", "成功"),
            ("心理健康：焦虑自评量表提醒，请完成本月评估", "APP", "待发送"),
        ]
        for i, (content, channel, status) in enumerate(contents):
            uid = user_ids[i % len(user_ids)]
            db.add(PushRecord(
                receiver=user_map[uid],
                receiver_id=uid,
                content=content,
                channel=channel,
                status=status,
                push_time=now - timedelta(hours=i * 2),
            ))
        db.flush()
        print(f"  -> 创建 {len(contents)} 条推送记录")

    # ============ 饮食方案 ============
    if db.query(DietPlan).count() == 0:
        plan_types = ["糖尿病膳食", "高血压膳食", "低盐低脂膳食", "均衡膳食", "减重膳食", "老年营养膳食"]
        statuses = ["执行中", "执行中", "执行中", "待调整", "执行中", "已暂停", "执行中", "执行中", "待调整", "执行中"]
        for i, uid in enumerate(user_ids[:10]):
            pt = plan_types[i % len(plan_types)]
            cal = 1500 + (i % 4) * 100
            db.add(DietPlan(
                user_id=uid,
                plan_type=pt,
                calorie_target=cal,
                carb_ratio=48 + (i % 8),
                protein_ratio=18 + (i % 5),
                fat_ratio=26 + (i % 5),
                status=statuses[i],
                update_date=datetime.now() - timedelta(days=i * 3),
            ))
        db.flush()
        print(f"  -> 创建 10 个饮食方案")

    # ============ 运动处方 ============
    if db.query(ExercisePrescription).count() == 0:
        types = ["快走", "瑜伽", "太极拳", "慢跑", "快走", "游泳", "骑车", "快走", "抗阻训练", "太极拳"]
        freqs = ["每天1次", "每周3次", "每天1次", "每周5次", "隔天1次", "每周3次", "每周5次", "每天1次", "每周3次", "隔天1次"]
        intens = ["中", "低", "低", "中", "低", "中", "高", "低", "高", "低"]
        cals = [220, 180, 120, 280, 160, 350, 400, 130, 320, 100]
        stats_list = ["执行中", "执行中", "执行中", "已完成", "执行中", "待开始", "执行中", "已暂停", "执行中", "执行中"]
        durs = [45, 60, 30, 30, 40, 45, 50, 30, 40, 30]
        for i, uid in enumerate(user_ids[:10]):
            db.add(ExercisePrescription(
                user_id=uid,
                exercise_type=types[i],
                duration=durs[i],
                frequency=freqs[i],
                intensity=intens[i],
                calories_burned=cals[i],
                status=stats_list[i],
                last_exercise_date=datetime.now() - timedelta(days=i),
            ))
        db.flush()
        print(f"  -> 创建 10 个运动处方")

    # ============ 心理评估 ============
    if db.query(MentalAssessment).count() == 0:
        assessments = [
            ("PHQ-9 抑郁症筛查量表", "抑郁评估", 9, "已完成", 6, 27, "轻度", -5),
            ("GAD-7 广泛性焦虑障碍量表", "焦虑评估", 7, "已完成", 12, 21, "中度", -10),
            ("PSS-10 压力感知量表", "压力评估", 10, "未完成", None, 40, None, None),
            ("PSQI 匹兹堡睡眠质量指数", "睡眠评估", 19, "已完成", 8, 21, "轻度", -12),
            ("SDS 抑郁自评量表", "抑郁评估", 20, "未完成", None, 80, None, None),
            ("SAS 焦虑自评量表", "焦虑评估", 20, "已完成", 45, 80, "轻度", -20),
        ]
        for name, atype, qc, status, score, ms, risk, days_ago in assessments:
            a = MentalAssessment(
                user_id=user_ids[0],
                name=name, type=atype, question_count=qc,
                status=status, score=score, max_score=ms, risk_level=risk,
                completed_at=datetime.now() + timedelta(days=days_ago) if days_ago else None,
            )
            db.add(a)
        db.flush()
        print(f"  -> 创建 {len(assessments)} 条心理评估")

    # ============ 心理健康文章 ============
    if db.query(MentalArticle).count() == 0:
        articles = [
            ("如何应对慢性病带来的焦虑情绪", "焦虑管理", "长期患病会产生不同程度的焦虑，本文介绍几种简单实用的焦虑缓解方法...", "王心理", 1256, "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", "慢性病患者常常面临情绪困扰，尤其是焦虑和担忧。以下是一些经过验证的焦虑管理技巧：\n\n1. 渐进性肌肉放松\n2. 478呼吸法\n3. 认知重构\n4. 定期运动\n5. 社交支持"),
            ("正念冥想入门指南：每天10分钟改变生活", "正念冥想", "正念冥想已被证实可有效降低压力和焦虑水平...", "李静心", 2034, "linear-gradient(135deg, #f093fb 0%, #f5576c 100%)", "正念冥想是一种将注意力集中在当下的练习方法。研究表明，每天10分钟即可带来显著改善。"),
            ("改善睡眠质量的8个科学方法", "睡眠改善", "良好的睡眠对慢性病管理至关重要...", "张安眠", 3102, "linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)", "1. 固定作息时间\n2. 睡前避免电子设备\n3. 卧室保持凉爽黑暗\n4. 限制咖啡因\n5. 建立睡前仪式"),
            ("慢性病患者情绪管理实用手册", "情绪调节", "情绪波动是慢性病管理的一大挑战...", "赵明心", 1876, "linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)", "情绪管理四步法：\n1. 识别\n2. 接纳\n3. 表达\n4. 调节"),
            ("工作压力与慢性病：如何找到平衡", "压力应对", "工作压力会加重慢性病症状...", "钱平衡", 1543, "linear-gradient(135deg, #fa709a 0%, #fee140 100%)", "1. 设定合理边界\n2. 学会说不\n3. 番茄工作法\n4. 每隔1小时活动"),
            ("呼吸练习：5种简单有效的放松技巧", "焦虑管理", "呼吸练习是最方便快捷的减压方法...", "王心理", 2567, "linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)", "1. 腹式呼吸\n2. 478呼吸法\n3. 方块呼吸\n4. 交替鼻孔呼吸\n5. 叹气式呼吸"),
        ]
        for title, cat, summary, author, rc, cover, content in articles:
            db.add(MentalArticle(
                title=title, category=cat, summary=summary,
                author=author, read_count=rc, cover_color=cover, content=content,
                publish_date=datetime.now() - timedelta(days=articles.index((title, cat, summary, author, rc, cover, content)) * 5),
            ))
        db.flush()
        print(f"  -> 创建 {len(articles)} 篇心理健康文章")

    # ============ 心理干预记录 ============
    if db.query(MentalIntervention).count() == 0:
        interventions = [
            ("焦虑情绪干预", "紧急", "患者因血糖持续偏高出现明显焦虑症状，GAD-7评分达到12分（中度焦虑）。已进行认知行为疗法初次会谈。", "认知行为疗法", "李心理咨询师", True, -2),
            ("睡眠质量评估与指导", "一般", "PSQI评分8分，存在入睡困难问题。提供睡眠卫生指导。", "心理健康教育", "张医生", False, -5),
            ("抑郁筛查随访", "重要", "PHQ-9评分从上月的10分下降至6分，抑郁症状有所改善。", "量表评估", "李心理咨询师", True, -10),
            ("正念减压训练", "一般", "组织小组正念冥想训练，共6名患者参加。", "正念减压疗法", "王正念导师", False, -15),
            ("药物依从性心理辅导", "重要", "患者因药物副作用产生抵触心理，通过动机访谈帮助理解用药重要性。", "动机访谈", "赵药师", True, -20),
            ("家属心理支持", "一般", "与患者家属沟通，指导如何提供有效的情感支持。", "家庭治疗", "李心理咨询师", False, -25),
        ]
        for title, level, content, method, operator, fu, days in interventions:
            db.add(MentalIntervention(
                user_id=user_ids[0],
                title=title, level=level, content=content,
                method=method, operator=operator, follow_up=fu,
                intervention_time=datetime.now() + timedelta(days=days),
            ))
        db.flush()
        print(f"  -> 创建 {len(interventions)} 条心理干预记录")

    # ============ 医务人员 (从 Oracle CSV 迁移) ============
    if db.query(MedicalEmployee).count() == 0:
        csv_path = os.path.join(os.path.dirname(__file__), "oracle_export", "medical_employees.csv")
        emp_count = 0
        if os.path.exists(csv_path):
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    name = (row.get("EMPLOYEE_NAME") or "").strip()
                    if not name:
                        continue
                    enable = row.get("ENABLE_STATUS", "1").strip()
                    if enable == "0":
                        continue
                    # 获取职称
                    title = (row.get("JOB_TITLE") or "").strip()
                    dept = (row.get("DEPT_NAME") or "").strip()
                    code = (row.get("EMPLOYEE_CODE") or "").strip()
                    db.add(MedicalEmployee(
                        employee_code=code,
                        name=name,
                        job_title=title,
                        dept_name=dept,
                        status=1,
                    ))
                    emp_count += 1
                    if emp_count >= 50:  # 最多导入50条
                        break
            db.flush()
            print(f"  -> 从 Oracle 导入 {emp_count} 条医务人员数据")
        else:
            # 回退：手工创建
            employees_data = [
                ("E001", "张建国", "主治医师", "全科"),
                ("E002", "李梅", "护士长", "随访科"),
                ("E003", "王小明", "健康管理师", "健管部"),
                ("E004", "刘芳", "营养师", "营养科"),
                ("E005", "陈志强", "护士", "随访科"),
                ("E006", "赵敏", "护士", "随访科"),
                ("E007", "周杰", "主治医师", "内分泌科"),
                ("E008", "孙丽", "健康管理师", "健管部"),
            ]
            for code, name, title, dept in employees_data:
                db.add(MedicalEmployee(employee_code=code, name=name, job_title=title, dept_name=dept))
            db.flush()
            print(f"  -> 创建 {len(employees_data)} 条医务人员数据 (手工)")

    # ============ 随访任务配置 ============
    if db.query(FollowUpTaskConfig).count() == 0:
        # 获取医务人员作为执行人
        emps = db.query(MedicalEmployee).filter(MedicalEmployee.status == 1).limit(8).all()
        emp_names = [e.name for e in emps] if emps else ["张建国", "李梅", "王小明", "刘芳"]

        configs_data = [
            ("糖尿病患者季度随访", "糖尿病", "电话随访", "每季度", 0),
            ("高血压用药跟踪", "高血压", "电话随访", "每月", 1),
            ("冠心病门诊复查", "冠心病", "门诊复查", "每季度", 2),
            ("糖尿病足筛查随访", "糖尿病", "上门随访", "每月", 3),
            ("高血压社区管理", "高血压", "上门随访", "每两周", 0),
            ("慢阻肺康复随访", "慢阻肺", "在线随访", "每月", 1),
            ("肾病透析随访", "肾病", "电话随访", "每周", 2),
            ("老年糖尿病综合管理", "糖尿病", "门诊复查", "每月", 3),
        ]
        patient_counts = [35, 42, 18, 28, 56, 15, 12, 22]
        for i, (name, dt, ft, freq, emp_idx) in enumerate(configs_data):
            aname = emp_names[emp_idx % len(emp_names)]
            db.add(FollowUpTaskConfig(
                name=name, disease_type=dt, follow_type=ft,
                frequency=freq, assignee_name=aname,
                patient_count=patient_counts[i],
                status="active" if i < 7 else "paused",
            ))
        db.flush()
        print(f"  -> 创建 {len(configs_data)} 条随访任务配置")

    # ============ 随访任务实例 ============
    if db.query(FollowUpTaskItem).count() == 0:
        configs = db.query(FollowUpTaskConfig).all()
        emps = db.query(MedicalEmployee).filter(MedicalEmployee.status == 1).limit(8).all()
        emp_names = [e.name for e in emps] if emps else ["张建国", "李梅", "王小明", "刘芳"]

        # 从用户列表生成任务
        task_count = 0
        times = ["08:30", "09:00", "09:30", "10:00", "10:30", "11:00", "14:00", "14:30", "15:00", "15:30"]
        priorities = ["高", "中", "中", "低", "中", "高", "低", "中", "高", "中"]
        statuses_pool = ["待处理", "待处理", "待处理", "已完成", "待处理", "已完成", "待处理", "已完成", "待处理", "待处理"]

        for cfg in configs:
            # 每个配置生成5-8个今日和近日任务
            for j in range(min(6, len(users))):
                u = users[j % len(users)]
                day_offset = j // 3  # 0, 0, 0, 1, 1, 1
                sch_date = today - timedelta(days=day_offset)
                st = statuses_pool[j % len(statuses_pool)]
                # 过去的日期且待处理 -> 已逾期
                if day_offset > 0 and st == "待处理":
                    st = "已逾期"
                item = FollowUpTaskItem(
                    config_id=cfg.id,
                    patient_id=u.id,
                    patient_name=u.name,
                    assignee_name=cfg.assignee_name or emp_names[j % len(emp_names)],
                    scheduled_date=sch_date,
                    scheduled_time=times[j % len(times)],
                    priority=priorities[j % len(priorities)],
                    status=st,
                    follow_type=cfg.follow_type,
                    completed_at=datetime.now() - timedelta(hours=j) if st == "已完成" else None,
                )
                db.add(item)
                task_count += 1
        db.flush()
        print(f"  -> 创建 {task_count} 条随访任务实例")

    # ============ 通话记录 (从 Oracle 随访记录迁移) ============
    if db.query(CallLog).count() == 0:
        csv_path = os.path.join(os.path.dirname(__file__), "oracle_export", "followup_records.csv")
        call_count = 0
        if os.path.exists(csv_path):
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f, delimiter="\t")
                for row in reader:
                    patient_name = (row.get("PATIENT_NAME") or "").strip()
                    phone = (row.get("PATIENT_PHONE") or "").strip()
                    doctor_name = (row.get("DOCTOR_NAME") or "").strip()
                    call_result = (row.get("CALL_RESULT") or "").strip()
                    call_dur = (row.get("CALL_DURATION") or "").strip()
                    handle_time_str = (row.get("HANDLE_TIME") or "").strip()

                    if not patient_name or not phone:
                        continue

                    # 映射 CALL_RESULT -> 状态
                    status_map = {"0": "已接通", "1": "未接通", "2": "忙线", "3": "未接通"}
                    status = status_map.get(call_result, "已接通")

                    # 解析时间
                    call_time = datetime.now() - timedelta(days=call_count % 30)
                    if handle_time_str:
                        try:
                            call_time = datetime.strptime(handle_time_str, "%Y-%m-%d %H:%M:%S")
                        except Exception:
                            pass

                    duration = int(call_dur) if call_dur.isdigit() else 0
                    # 给有接通状态的补充随机时长
                    if status == "已接通" and duration == 0:
                        duration = 120 + (call_count * 37) % 300  # 2-7分钟

                    # 尝试关联已有用户
                    matched_user = db.query(User).filter(User.phone == phone).first()
                    patient_id = matched_user.id if matched_user else user_ids[call_count % len(user_ids)]

                    db.add(CallLog(
                        patient_id=patient_id,
                        patient_name=patient_name,
                        phone=phone,
                        operator_name=doctor_name or "系统",
                        call_time=call_time,
                        duration=duration,
                        status=status,
                        remark=f"随访通话 - {row.get('PLAN_CONFIG_NAME', '')}".strip(),
                    ))
                    call_count += 1
            db.flush()
            print(f"  -> 从 Oracle 导入 {call_count} 条通话记录")
        else:
            # 回退：手工创建
            call_data = [
                ("王建华", "13800001234", "李梅", 312, "已接通", "血糖控制良好，继续当前方案"),
                ("李秀英", "13900005678", "张建国", 225, "已接通", "血压偏高，建议复查"),
                ("张明远", "13700009012", "王小明", 0, "未接通", ""),
                ("刘桂芬", "13600003456", "刘芳", 443, "已接通", "肾功能指标需复查"),
                ("陈大勇", "13500007890", "李梅", 187, "已接通", "用药依从性好"),
                ("赵淑芳", "13400002345", "陈志强", 0, "忙线", ""),
                ("孙伟民", "13300006789", "赵敏", 356, "已接通", "运动康复情况良好"),
                ("周美玲", "13200000123", "周杰", 198, "已接通", "饮食控制需加强"),
            ]
            for i, (pn, ph, op, dur, st, rem) in enumerate(call_data):
                uid = user_ids[i % len(user_ids)]
                db.add(CallLog(
                    patient_id=uid, patient_name=pn, phone=ph,
                    operator_name=op, call_time=datetime.now() - timedelta(hours=i * 2),
                    duration=dur, status=st, remark=rem,
                ))
            db.flush()
            print(f"  -> 创建 {len(call_data)} 条通话记录 (手工)")

    # ============ 重点人群 (从 Oracle crowd_patients 迁移) ============
    if db.query(KeyPopulationRecord).count() == 0:
        csv_path = os.path.join(os.path.dirname(__file__), "oracle_export", "crowd_patients.csv")
        kp_count = 0
        if os.path.exists(csv_path):
            # 加载患者信息用于关联
            patients_csv = os.path.join(os.path.dirname(__file__), "oracle_export", "patients.csv")
            patient_info = {}
            if os.path.exists(patients_csv):
                with open(patients_csv, "r", encoding="utf-8") as f:
                    pr = csv.DictReader(f, delimiter="\t")
                    for prow in pr:
                        pk = (prow.get("PK_PATIENT_INFO") or "").strip()
                        if pk:
                            patient_info[pk] = {
                                "name": (prow.get("PATIENT_NAME") or prow.get("NAME") or "").strip(),
                                "gender": (prow.get("SEX") or prow.get("GENDER") or "").strip(),
                                "age": 0,
                            }

            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f, delimiter="\t")
                seen = set()
                for row in reader:
                    pk_patient = (row.get("PK_PATIENT_INFO") or "").strip()
                    crowd_name = (row.get("CROWD_NAME") or "").strip()
                    risk_level_raw = (row.get("RISK_LEVEL") or "1").strip()
                    state = (row.get("STATE") or "1").strip()

                    if state != "1" or not crowd_name:
                        continue
                    # 去重 (同一患者+同一分类)
                    key = f"{pk_patient}_{crowd_name}"
                    if key in seen:
                        continue
                    seen.add(key)

                    risk_map = {"1": "低风险", "2": "中风险", "3": "高风险"}
                    risk_level = risk_map.get(risk_level_raw, "中风险")

                    pinfo = patient_info.get(pk_patient, {})
                    name = pinfo.get("name", f"患者{kp_count + 1}")
                    gender = pinfo.get("gender", "")
                    # 映射性别
                    if gender in ("1", "男性"):
                        gender = "男"
                    elif gender in ("2", "女性"):
                        gender = "女"

                    # 生成标签和分类
                    tags = [crowd_name]
                    cat_map = {
                        "高血压": "hypertension", "糖尿病": "diabetes",
                        "脑卒中": "stroke", "冠心病": "chd", "心包炎": "pericarditis",
                    }
                    categories = [cat_map.get(crowd_name, crowd_name)]

                    mgmt_statuses = ["规范管理", "加强管理", "常规管理", "专案管理"]
                    mgmt = mgmt_statuses[kp_count % len(mgmt_statuses)]

                    # 尝试匹配已有用户
                    matched_user = db.query(User).filter(User.name == name).first() if name else None
                    uid = matched_user.id if matched_user else None
                    age = matched_user.age if matched_user and matched_user.age else 50 + (kp_count % 30)

                    db.add(KeyPopulationRecord(
                        user_id=uid,
                        name=name if name else f"患者{kp_count + 1}",
                        age=age,
                        gender=gender or ("男" if kp_count % 2 == 0 else "女"),
                        crowd_name=crowd_name,
                        risk_level=risk_level,
                        mgmt_status=mgmt,
                        tags=tags,
                        categories=categories,
                        last_visit_date=today - timedelta(days=kp_count % 60),
                        enrollment_date=today - timedelta(days=180 + kp_count * 5),
                        status=1,
                    ))
                    kp_count += 1
                    if kp_count >= 100:  # 限制最多100条
                        break
            db.flush()
            print(f"  -> 从 Oracle 导入 {kp_count} 条重点人群数据")
        else:
            # 回退：手工创建
            kp_data = [
                ("张伟", 65, "男", "高血压", "高风险", "规范管理", ["高血压", "高血脂"]),
                ("李芳", 58, "女", "糖尿病", "中风险", "加强管理", ["糖尿病"]),
                ("王强", 72, "男", "高血压", "高风险", "专案管理", ["高血压", "冠心病"]),
                ("赵敏", 45, "女", "糖尿病", "低风险", "常规管理", ["糖尿病"]),
                ("陈建国", 68, "男", "高血压", "中风险", "规范管理", ["高血压"]),
                ("刘婷", 32, "女", "糖尿病", "中风险", "加强管理", ["糖尿病", "肥胖"]),
                ("孙磊", 55, "男", "高血压", "高风险", "加强管理", ["高血压", "糖尿病"]),
                ("周雪梅", 62, "女", "高血压", "中风险", "规范管理", ["高血压", "骨质疏松"]),
                ("小明", 6, "男", "儿童", "低风险", "常规管理", ["哮喘"]),
                ("吴秀英", 70, "女", "高血压", "高风险", "专案管理", ["高血压", "糖尿病", "冠心病"]),
            ]
            for i, (name, age, gender, crowd, risk, mgmt, tags) in enumerate(kp_data):
                uid = user_ids[i % len(user_ids)] if user_ids else None
                db.add(KeyPopulationRecord(
                    user_id=uid, name=name, age=age, gender=gender,
                    crowd_name=crowd, risk_level=risk, mgmt_status=mgmt,
                    tags=tags, categories=[],
                    last_visit_date=today - timedelta(days=i * 5),
                    enrollment_date=today - timedelta(days=180),
                    status=1,
                ))
            db.flush()
            print(f"  -> 创建 {len(kp_data)} 条重点人群数据 (手工)")

    db.commit()
    db.close()
    print("\n种子数据填充完成!")


if __name__ == "__main__":
    seed()
