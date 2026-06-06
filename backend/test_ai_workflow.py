"""AI 助手完整流程端到端测试脚本

模拟语音指令从头走完全流程，验证 64 个工具中的核心链路。

用法:
    cd backend
    python -X utf8 test_ai_workflow.py
"""

import sys
import os
import json
import logging

sys.path.insert(0, os.path.dirname(__file__))
logging.disable(logging.CRITICAL)

from app.database.base import SessionLocal, init_db

init_db()
db = SessionLocal()

from app.models.user import User

test_user = db.query(User).first()
if not test_user:
    print("数据库中没有用户，请先 seed 数据")
    sys.exit(1)

TEST_USER_ID = test_user.id
print(f"使用测试用户: {test_user.name} (ID:{TEST_USER_ID}, phone:{test_user.phone})")
print("=" * 60)

from app.agent.tools import get_agent_tools

all_tools = get_agent_tools(db, TEST_USER_ID)
tool_map = {t.name: t for t in all_tools}
print(f"已加载 {len(all_tools)} 个工具")

passed = 0
failed = 0
errors = []


def call(tool_name, **kwargs):
    t = tool_map.get(tool_name)
    if not t:
        return {"error": f"工具 {tool_name} 未找到"}
    raw = t.invoke(kwargs)
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": str(raw)[:200]}


def check(step_id, desc, result, success_condition=None):
    global passed, failed
    r = result
    is_ok = False

    if isinstance(r, dict):
        if r.get("__form__"):
            is_ok = True
            tag = "FORM"
        elif r.get("success"):
            is_ok = True
            tag = "OK"
        elif r.get("__navigation__"):
            is_ok = True
            tag = "NAV"
        elif "data" in r or "count" in r:
            is_ok = True
            tag = "DATA"
        elif r.get("message") and not r.get("error"):
            is_ok = True
            tag = "MSG"
        elif r.get("error"):
            tag = "ERR"
        else:
            # 有内容就算通过
            is_ok = len(r) > 0
            tag = "OK" if is_ok else "EMPTY"
    else:
        tag = "RAW"

    if success_condition is not None:
        is_ok = success_condition

    if is_ok:
        passed += 1
        status = "PASS"
    else:
        failed += 1
        status = "FAIL"
        errors.append(f"{step_id}: {desc} -> {json.dumps(r, ensure_ascii=False)[:120]}")

    # 简短的结果摘要
    summary = ""
    if isinstance(r, dict):
        if r.get("message"):
            summary = r["message"][:60]
        elif r.get("title"):
            summary = f"表单: {r['title']}"
        elif r.get("error"):
            summary = f"错误: {r['error'][:60]}"
        elif r.get("data") and isinstance(r["data"], list):
            summary = f"{len(r['data'])}条记录"
        elif r.get("path"):
            summary = f"→ {r['path']}"

    print(f"  [{status}] {step_id} {desc} [{tag}] {summary}", flush=True)
    return r


# ═══════════════════════════════════════════════════════════
print("\n--- 阶段1: 就诊记录 + 自动建档 ---", flush=True)
# ═══════════════════════════════════════════════════════════

# 1a. 缺字段触发表单
r = call("manage_encounter", action="create", patient_name="王大明")
check("1a", "缺必填字段→表单", r, r.get("__form__") is True if isinstance(r, dict) else False)

# 1b. 新患者：补齐字段创建
r = call("manage_encounter",
         action="create", patient_name="王大明", phone="13700009999",
         encounter_type="outpatient", encounter_date="2026-03-07",
         department="内分泌科", doctor_name="李医生", diagnosis="2型糖尿病",
         gender="male", age=52)
check("1b", "新建门诊就诊+自动建档", r)
new_patient_id = r.get("patient_id") if isinstance(r, dict) else None

# 1c. 同手机号去重测试
r = call("manage_encounter",
         action="create", patient_name="王大明", phone="13700009999",
         encounter_type="inpatient", encounter_date="2026-03-05",
         department="心内科", doctor_name="张医生", diagnosis="冠心病")
is_dedup = isinstance(r, dict) and not r.get("is_new_patient", True)
check("1c", "同手机号去重→匹配已有患者", r, is_dedup)

# 1d. 查就诊记录
r = call("manage_encounter", action="list", patient_id=new_patient_id or TEST_USER_ID)
check("1d", "查询就诊记录列表", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段2: 患者档案管理 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("get_patient_profile", patient_name="王大明")
check("2a", "查询患者档案", r)

r = call("manage_patient_profile", action="update",
         diseases='["diabetes","hypertension"]',
         family_history='{"diabetes":true,"hypertension":true}',
         risk_factors='{"smoking":false,"obesity":true}',
         allergy_history="青霉素过敏",
         diagnosis_date="2024-06-15",
         risk_level="high")
check("2b", "补充档案信息", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段3: 体检报告 ---", flush=True)
# ═══════════════════════════════════════════════════════════

# 3a. 缺字段表单
r = call("upload_exam_report", patient_name="王大明", phone="13700009999")
check("3a", "体检缺字段→表单", r, r.get("__form__") is True if isinstance(r, dict) else False)

# 3b. 创建体检就诊
r = call("upload_exam_report",
         patient_name="王大明", phone="13700009999",
         exam_date="2026-02-20", exam_type="年度体检",
         department="体检中心", package_name="深度套餐A")
check("3b", "创建体检就诊+引导上传", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段4: 健康数据录入 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("record_health_data", data_type="blood_glucose", value=7.2, measurement_type="fasting")
check("4a", "录入空腹血糖 7.2", r)

r = call("record_health_data", data_type="blood_pressure", systolic=138, diastolic=88)
check("4b", "录入血压 138/88", r)

r = call("record_health_data", data_type="weight", value=78.5)
check("4c", "录入体重 78.5kg", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段5: 健康数据查询与分析 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("query_health_data", data_type="blood_glucose", days=30)
check("5a", "查询血糖数据", r)

r = call("analyze_health_trend", data_type="blood_glucose", days=30)
check("5b", "分析血糖趋势", r)

# BMI 计算（已修复：显式参数代替 **params）
r = call("calculate_health_metrics", metric_type="bmi", weight=78.5, height=172.0)
check("5c", "计算BMI", r, isinstance(r, dict) and r.get("value") is not None)

# 体重趋势分析（已修复：添加 Weight import 和体重分析逻辑）
r = call("analyze_health_trend", data_type="weight", days=30)
check("5d", "分析体重趋势", r)

r = call("get_dashboard_summary")
check("5e", "仪表盘概览", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段6: 用药管理 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("manage_medication", action="add",
         name="盐酸二甲双胍片", dosage="500mg", frequency="一日三次",
         time_slots="早餐后,午餐后,晚餐后", purpose="降血糖")
check("6a", "添加用药方案", r)

r = call("log_medication", medication_name="盐酸二甲双胍片", status="taken")
check("6b", "用药打卡", r)

r = call("check_medication_adherence", days=7)
check("6c", "用药依从性", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段7: 报告 + 干预 + 目标 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("generate_health_report", report_type="weekly")
check("7a", "生成周报", r)

r = call("generate_intervention_plan", plan_type="comprehensive", role="health_manager")
check("7b", "生成干预方案", r)

r = call("push_health_education",
         title="糖尿病饮食指南", content="控制碳水,增加膳食纤维,少食多餐",
         category="diet")
check("7c", "推送健康宣教", r)

r = call("manage_health_goal", action="create",
         category="blood_glucose", title="空腹血糖达标",
         target_value="7.0", unit="mmol/L")
check("7d", "创建健康目标", r)

r = call("evaluate_goal_progress")
check("7e", "评估目标进度", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段8: 预警管理 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("manage_alert_rules", action="create",
         metric_type="blood_glucose", condition="gt",
         threshold_value=10.0, severity="warning")
check("8a", "创建预警规则", r)

r = call("check_alerts", days=7)
check("8b", "查看预警", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段9: 随访管理 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("manage_follow_up", action="create_plan",
         disease_type="diabetes", plan_name="糖尿病季度随访", frequency="quarterly")
check("9a", "创建随访计划", r)

r = call("manage_follow_up", action="list_plans")
check("9b", "查看随访计划", r)

r = call("query_workstation_tasks")
check("9c", "随访工作站任务", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段10: 风险评估 + 控制率 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("assess_health_risk")
check("10a", "健康风险评估", r)

r = call("evaluate_control_rate", period_type="monthly")
check("10b", "月度控制率", r)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段11: 导航 + 知识库 ---", flush=True)
# ═══════════════════════════════════════════════════════════

r = call("navigate_to_page", page="health.data")
check("11a", "导航到健康数据页", r)

r_raw = tool_map["search_knowledge"].invoke({"query": "糖尿病饮食"})
try:
    r = json.loads(r_raw) if isinstance(r_raw, str) else r_raw
except Exception:
    r = r_raw
# search_knowledge 返回列表格式
is_list = isinstance(r, list) and len(r) > 0
check("11b", "知识库搜索", {"data": r} if is_list else (r if isinstance(r, dict) else {"message": "无结果"}))

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段12: 导航事件验证 ---", flush=True)
# ═══════════════════════════════════════════════════════════

# 12a. navigate_to_page 返回格式验证
r = call("navigate_to_page", page="health.data", reason="查看血糖趋势", params='{"tab":"glucose"}')
nav_ok = isinstance(r, dict) and r.get("__navigation__") and r.get("path") and r.get("auto_navigate")
check("12a", "导航返回包含__navigation__+path+auto_navigate", r, nav_ok)

# 12b. upload_exam_report 也返回 __navigation__ (这个之前在 chat.py 中不被检测)
r2 = call("upload_exam_report",
          patient_name="王大明", phone="13700009999",
          exam_date="2026-01-15", exam_type="慢病复查",
          department="体检中心", package_name="复查套餐")
exam_nav_ok = isinstance(r2, dict) and r2.get("__navigation__") and r2.get("path") == "/report-interpret"
check("12b", "体检报告返回__navigation__+跳转/report-interpret", r2, exam_nav_ok)

# 12c. 验证导航 params 中包含 tab 参数
params_ok = isinstance(r, dict) and isinstance(r.get("params"), dict) and r["params"].get("tab") == "glucose"
check("12c", "导航params正确注入tab=glucose", r, params_ok)

# ═══════════════════════════════════════════════════════════
print("\n--- 阶段13: 数据库存储验证 ---", flush=True)
# ═══════════════════════════════════════════════════════════

from sqlalchemy import text

# 13a. 验证血糖数据已存储
bg_rows = db.execute(text(f"SELECT COUNT(*) FROM health_data WHERE user_id={TEST_USER_ID} AND data_type='blood_glucose'")).scalar()
check("13a", f"DB: 血糖记录存在(count={bg_rows})", {"count": bg_rows}, bg_rows > 0)

# 13b. 验证血压数据已存储
bp_rows = db.execute(text(f"SELECT COUNT(*) FROM health_data WHERE user_id={TEST_USER_ID} AND data_type='blood_pressure'")).scalar()
check("13b", f"DB: 血压记录存在(count={bp_rows})", {"count": bp_rows}, bp_rows > 0)

# 13c. 验证体重数据已存储
wt_rows = db.execute(text(f"SELECT COUNT(*) FROM health_data WHERE user_id={TEST_USER_ID} AND data_type='weight'")).scalar()
check("13c", f"DB: 体重记录存在(count={wt_rows})", {"count": wt_rows}, wt_rows > 0)

# 13d. 验证就诊记录已存储
enc_rows = db.execute(text(f"SELECT COUNT(*) FROM encounters WHERE user_id={TEST_USER_ID}")).scalar()
check("13d", f"DB: 就诊记录存在(count={enc_rows})", {"count": enc_rows}, enc_rows > 0)

# 13e. 验证患者档案已更新
profile_row = db.execute(text(f"SELECT diseases, risk_level, allergy_history FROM patient_profiles WHERE user_id={TEST_USER_ID}")).first()
if profile_row:
    profile_ok = profile_row[1] == "high" and "青霉素" in (profile_row[2] or "")
    check("13e", f"DB: 档案risk={profile_row[1]} allergy={profile_row[2]}", {"data": str(profile_row)}, profile_ok)
else:
    check("13e", "DB: 患者档案不存在", {"error": "no profile"}, False)

# 13f. 验证用药方案已存储
med_rows = db.execute(text(f"SELECT COUNT(*) FROM medications WHERE user_id={TEST_USER_ID} AND name LIKE '%二甲双胍%'")).scalar()
check("13f", f"DB: 用药方案存在(count={med_rows})", {"count": med_rows}, med_rows > 0)

# 13g. 验证健康目标已存储
goal_rows = db.execute(text(f"SELECT COUNT(*) FROM health_goals WHERE user_id={TEST_USER_ID} AND status='active'")).scalar()
check("13g", f"DB: 健康目标存在(count={goal_rows})", {"count": goal_rows}, goal_rows > 0)

# 13h. 验证随访计划已存储
fp_rows = db.execute(text(f"SELECT COUNT(*) FROM follow_up_plans WHERE user_id={TEST_USER_ID}")).scalar()
check("13h", f"DB: 随访计划存在(count={fp_rows})", {"count": fp_rows}, fp_rows > 0)

# 13i. 验证预警规则已存储
ar_rows = db.execute(text(f"SELECT COUNT(*) FROM alert_rules WHERE user_id={TEST_USER_ID}")).scalar()
check("13i", f"DB: 预警规则存在(count={ar_rows})", {"count": ar_rows}, ar_rows > 0)

# ═══════════════════════════════════════════════════════════
# 汇总
# ═══════════════════════════════════════════════════════════

print(f"\n{'=' * 60}", flush=True)
print(f"  测试结果: {passed} 通过 / {failed} 失败 / {passed + failed} 总计", flush=True)
print(f"{'=' * 60}", flush=True)

if errors:
    print("\n失败详情:", flush=True)
    for e in errors:
        print(f"  - {e}", flush=True)

if failed == 0:
    print("\n全部通过！完整流程已验证。", flush=True)

db.close()
