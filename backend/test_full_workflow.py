"""AI助手完整流程演示脚本 - 自动化测试
按照 AI助手完整流程演示脚本.md 逐步执行，验证每个阶段的工具调用是否正确。
"""

import json
import os
import sys
import logging
from datetime import datetime

# 禁用 SQL 日志
os.environ["SQLALCHEMY_ECHO"] = "0"
logging.disable(logging.WARNING)

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine(os.getenv("DATABASE_URL"), echo=False)
Session = sessionmaker(bind=engine)
db = Session()

# ========== 工具加载 ==========
from app.agent.tools.encounter import register as reg_encounter
from app.agent.tools.health_data import register as reg_health_data
from app.agent.tools.profile import register as reg_profile
from app.agent.tools.medication import register as reg_medication
from app.agent.tools.followup import register as reg_followup
from app.agent.tools.alert import register as reg_alert
from app.agent.tools.report_goal import register as reg_report_goal
from app.agent.tools.knowledge import register as reg_knowledge

# 用一个不存在的 user_id 作为"医生"，避免和真实数据冲突
DOCTOR_USER_ID = 1

# 全局跟踪
PATIENT_ID = None  # 测试中创建/匹配到的患者ID
RESULTS = []  # 测试结果
TODAY = datetime.now().strftime("%Y-%m-%d")


def load_tools(register_func):
    """加载工具并返回工具字典 {name: tool}"""
    tools = register_func(db, DOCTOR_USER_ID)
    return {t.name: t for t in tools}


def call_tool(tools_dict, tool_name, params, expect_success=True):
    """调用工具并返回解析后的JSON"""
    tool = tools_dict.get(tool_name)
    if not tool:
        return {"error": f"工具 {tool_name} 未找到"}
    try:
        raw = tool.invoke(params)
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw": raw}
    except Exception as e:
        return {"error": str(e)}


def test_step(stage, step, description, result, check_fn):
    """记录测试结果"""
    passed = False
    detail = ""
    try:
        passed, detail = check_fn(result)
    except Exception as e:
        detail = f"检查异常: {e}"

    status = "✅ PASS" if passed else "❌ FAIL"
    RESULTS.append({
        "stage": stage, "step": step, "desc": description,
        "passed": passed, "detail": detail,
    })
    print(f"  {status} [{step}] {description}")
    if not passed:
        print(f"         详情: {detail}")
        print(f"         返回: {json.dumps(result, ensure_ascii=False)[:200]}")
    return passed


# ========== 阶段 1：接入患者 ==========
def test_stage_1():
    global PATIENT_ID
    print("\n" + "=" * 60)
    print("阶段 1：接入患者 — 创建就诊记录")
    print("=" * 60)

    tools = load_tools(reg_encounter)

    # 1.1 信息不完整 → 返回表单
    print("\n--- 1.1 发起门诊就诊（信息不完整）---")
    r = call_tool(tools, "manage_encounter", {
        "action": "create",
        "patient_name": "王大明",
    })
    test_step("1", "1.1", "信息不全时返回表单提示", r,
              lambda r: (r.get("__form__") is True, f"__form__={r.get('__form__')}"))

    # 1.2 补齐信息后创建
    print("\n--- 1.2 补齐信息后创建 ---")
    r = call_tool(tools, "manage_encounter", {
        "action": "create",
        "patient_name": "王大明",
        "phone": "13700009999",
        "encounter_type": "outpatient",
        "encounter_date": TODAY,
        "gender": "male",
        "age": 52,
        "department": "内分泌科",
        "doctor_name": "李医生",
        "diagnosis": "2型糖尿病",
    })
    test_step("1", "1.2", "创建门诊就诊成功", r,
              lambda r: (r.get("success") is True, r.get("message", "")))

    if r.get("patient_id"):
        PATIENT_ID = r["patient_id"]
        print(f"  → 患者ID: {PATIENT_ID}")

    # 1.3 同一患者住院就诊（去重）
    print("\n--- 1.3 同一患者再次就诊（自动去重）---")
    r = call_tool(tools, "manage_encounter", {
        "action": "create",
        "patient_name": "王大明",
        "phone": "13700009999",
        "encounter_type": "inpatient",
        "encounter_date": "2026-03-05",
        "department": "心内科",
        "doctor_name": "张医生",
        "diagnosis": "冠心病",
    })
    test_step("1", "1.3a", "创建住院就诊成功", r,
              lambda r: (r.get("success") is True, r.get("message", "")))
    test_step("1", "1.3b", "匹配已有患者（非新建）", r,
              lambda r: (r.get("is_new_patient") is False, f"is_new_patient={r.get('is_new_patient')}"))

    # 1.4 查看就诊记录
    print("\n--- 1.4 查看就诊记录 ---")
    r = call_tool(tools, "manage_encounter", {
        "action": "list",
        "patient_name": "王大明",
    })
    count = r.get("count", 0)
    has_outpatient = any(d.get("encounter_type") == "outpatient" for d in r.get("data", []))
    has_inpatient = any(d.get("encounter_type") == "inpatient" for d in r.get("data", []))
    test_step("1", "1.4a", "查到就诊记录", r,
              lambda r: (count >= 2, f"记录数={count}"))
    test_step("1", "1.4b", "包含门诊记录", r,
              lambda r: (has_outpatient, f"has_outpatient={has_outpatient}"))
    test_step("1", "1.4c", "包含住院记录", r,
              lambda r: (has_inpatient, f"has_inpatient={has_inpatient}"))


# ========== 阶段 2：完善患者档案 ==========
def test_stage_2():
    print("\n" + "=" * 60)
    print("阶段 2：完善患者档案")
    print("=" * 60)

    # 需要用 PATIENT_ID 加载工具
    tools = load_tools(reg_profile)

    # 2.1 查看当前档案
    print("\n--- 2.1 查看当前档案 ---")
    r = call_tool(tools, "get_patient_profile", {
        "patient_name": "王大明",
    })
    test_step("2", "2.1", "查询档案成功", r,
              lambda r: ("error" not in r, r.get("error", "OK")))

    # 2.2 补充档案详情 — 使用 patient_id 切换上下文
    print("\n--- 2.2 补充档案详情 ---")
    # 先用 patient_id 加载工具
    profile_tools = {t.name: t for t in reg_profile(db, PATIENT_ID)}
    r = call_tool(profile_tools, "manage_patient_profile", {
        "action": "update",
        "diseases": '["diabetes","hypertension"]',
        "family_history": '["diabetes","hypertension"]',
        "risk_factors": '["drinking","obesity"]',
        "allergy_history": "青霉素过敏",
        "diagnosis_date": "2024-06-15",
        "risk_level": "high",
    })
    test_step("2", "2.2", "更新档案成功", r,
              lambda r: (r.get("success") is True or "已更新" in r.get("message", ""),
                         r.get("message", str(r))))


# ========== 阶段 3：体检报告 ==========
def test_stage_3():
    print("\n" + "=" * 60)
    print("阶段 3：体检报告上传与解读")
    print("=" * 60)

    tools = load_tools(reg_encounter)

    # 3.1 信息不完整
    print("\n--- 3.1 发起体检（信息不完整）---")
    r = call_tool(tools, "manage_encounter", {
        "action": "create",
        "patient_name": "王大明",
        "phone": "13700009999",
        "encounter_type": "exam",
    })
    test_step("3", "3.1", "缺少日期时返回表单提示", r,
              lambda r: (r.get("__form__") is True, f"__form__={r.get('__form__')}"))

    # 3.2 补齐后创建
    print("\n--- 3.2 补齐后创建体检记录 ---")
    r = call_tool(tools, "manage_encounter", {
        "action": "create",
        "patient_name": "王大明",
        "phone": "13700009999",
        "encounter_type": "exam",
        "encounter_date": "2026-02-20",
        "department": "体检中心",
        "detail": '{"package_name": "深度体检套餐A"}',
    })
    test_step("3", "3.2", "创建体检就诊记录成功", r,
              lambda r: (r.get("success") is True, r.get("message", "")))


# ========== 阶段 4：录入健康数据 ==========
def test_stage_4():
    print("\n" + "=" * 60)
    print("阶段 4：录入健康数据")
    print("=" * 60)

    # 用患者ID加载工具
    tools = {t.name: t for t in reg_health_data(db, PATIENT_ID)}

    # 4.1 录入血糖
    print("\n--- 4.1 录入血糖 ---")
    r = call_tool(tools, "record_health_data", {
        "data_type": "blood_glucose",
        "value": 7.2,
        "measurement_type": "fasting",
    })
    test_step("4", "4.1", "录入血糖成功", r,
              lambda r: ("error" not in r and ("success" in r or "已记录" in str(r) or "已录入" in str(r) or "mmol" in str(r).lower()),
                         str(r)[:100]))

    # 4.2 录入血压
    print("\n--- 4.2 录入血压 ---")
    r = call_tool(tools, "record_health_data", {
        "data_type": "blood_pressure",
        "systolic": 138,
        "diastolic": 88,
    })
    test_step("4", "4.2", "录入血压成功", r,
              lambda r: ("error" not in r and ("success" in r or "已记录" in str(r) or "已录入" in str(r) or "mmHg" in str(r)),
                         str(r)[:100]))

    # 4.3 录入体重
    print("\n--- 4.3 录入体重 ---")
    r = call_tool(tools, "record_health_data", {
        "data_type": "weight",
        "value": 78.5,
    })
    test_step("4", "4.3", "录入体重成功", r,
              lambda r: ("error" not in r and ("success" in r or "已记录" in str(r) or "已录入" in str(r) or "kg" in str(r).lower()),
                         str(r)[:100]))


# ========== 阶段 5：健康数据查询与分析 ==========
def test_stage_5():
    print("\n" + "=" * 60)
    print("阶段 5：健康数据查询与分析")
    print("=" * 60)

    tools = {t.name: t for t in reg_health_data(db, PATIENT_ID)}

    # 5.1 查询血糖记录
    print("\n--- 5.1 查询血糖记录 ---")
    r = call_tool(tools, "query_health_data", {
        "data_type": "blood_glucose",
        "days": 30,
    })
    test_step("5", "5.1", "查询血糖有数据", r,
              lambda r: ("error" not in r and (r.get("count", 0) > 0 or len(r.get("data", [])) > 0 or "7.2" in str(r)),
                         str(r)[:150]))

    # 5.2 血糖趋势分析
    print("\n--- 5.2 血糖趋势分析 ---")
    r = call_tool(tools, "analyze_health_trend", {
        "data_type": "blood_glucose",
        "days": 30,
    })
    test_step("5", "5.2", "趋势分析返回结果", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 5.3 仪表盘概览
    print("\n--- 5.3 仪表盘概览 ---")
    r = call_tool(tools, "get_dashboard_summary", {})
    test_step("5", "5.3", "仪表盘返回数据", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 6：用药管理 ==========
def test_stage_6():
    print("\n" + "=" * 60)
    print("阶段 6：用药管理")
    print("=" * 60)

    tools = {t.name: t for t in reg_medication(db, PATIENT_ID)}

    # 6.1 添加用药方案
    print("\n--- 6.1 添加用药方案 ---")
    r = call_tool(tools, "manage_medication", {
        "action": "add",
        "name": "盐酸二甲双胍片",
        "dosage": "500mg",
        "frequency": "一日三次",
        "time_slots": '["08:00","12:00","18:00"]',
        "purpose": "降血糖",
    })
    test_step("6", "6.1", "添加用药成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 6.2 用药打卡
    print("\n--- 6.2 用药打卡 ---")
    r = call_tool(tools, "log_medication", {
        "medication_name": "二甲双胍",
        "status": "taken",
    })
    test_step("6", "6.2", "用药打卡成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 6.3 用药依从性
    print("\n--- 6.3 用药依从性 ---")
    r = call_tool(tools, "check_medication_adherence", {
        "days": 7,
    })
    test_step("6", "6.3", "依从性查询成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 7：报告、干预与目标 ==========
def test_stage_7():
    print("\n" + "=" * 60)
    print("阶段 7：报告、干预与目标")
    print("=" * 60)

    report_tools = {t.name: t for t in reg_report_goal(db, PATIENT_ID)}
    alert_tools = {t.name: t for t in reg_alert(db, PATIENT_ID)}

    # 7.1 生成健康周报
    print("\n--- 7.1 生成健康周报 ---")
    r = call_tool(report_tools, "generate_health_report", {
        "report_type": "weekly",
    })
    test_step("7", "7.1", "生成周报成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 7.2 生成干预方案
    print("\n--- 7.2 生成干预方案 ---")
    r = call_tool(alert_tools, "generate_intervention_plan", {
        "plan_type": "comprehensive",
    })
    test_step("7", "7.2", "生成干预方案成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 7.3 推送健康宣教
    print("\n--- 7.3 推送健康宣教 ---")
    r = call_tool(alert_tools, "push_health_education", {
        "title": "糖尿病饮食指南",
        "content": "控制碳水、增加膳食纤维、少食多餐",
        "category": "diet",
    })
    test_step("7", "7.3", "推送宣教成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 7.4 创建健康目标
    print("\n--- 7.4 创建健康目标 ---")
    r = call_tool(report_tools, "manage_health_goal", {
        "action": "create",
        "category": "blood_glucose",
        "title": "空腹血糖达标",
        "target_value": "7.0",
        "unit": "mmol/L",
    })
    test_step("7", "7.4", "创建目标成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 7.5 评估目标进度
    print("\n--- 7.5 评估目标进度 ---")
    r = call_tool(report_tools, "evaluate_goal_progress", {})
    test_step("7", "7.5", "评估目标进度成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 8：预警管理 ==========
def test_stage_8():
    print("\n" + "=" * 60)
    print("阶段 8：预警管理")
    print("=" * 60)

    tools = {t.name: t for t in reg_alert(db, PATIENT_ID)}

    # 8.1 创建预警规则
    print("\n--- 8.1 创建预警规则 ---")
    r = call_tool(tools, "manage_alert_rules", {
        "action": "create",
        "metric_type": "blood_glucose_high",
        "condition": "gt",
        "threshold_value": 10.0,
        "severity": "warning",
    })
    test_step("8", "8.1", "创建预警规则成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 8.2 查看预警
    print("\n--- 8.2 查看预警 ---")
    r = call_tool(tools, "check_alerts", {
        "days": 7,
    })
    test_step("8", "8.2", "查看预警成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 9：随访管理 ==========
def test_stage_9():
    print("\n" + "=" * 60)
    print("阶段 9：随访管理")
    print("=" * 60)

    tools = {t.name: t for t in reg_followup(db, PATIENT_ID)}

    # 9.1 创建随访计划
    print("\n--- 9.1 创建随访计划 ---")
    r = call_tool(tools, "manage_follow_up", {
        "action": "create_plan",
        "disease_type": "diabetes",
        "frequency": "quarterly",
        "plan_name": "糖尿病季度随访",
    })
    test_step("9", "9.1", "创建随访计划成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 9.2 查看随访计划
    print("\n--- 9.2 查看随访计划 ---")
    r = call_tool(tools, "manage_follow_up", {
        "action": "list_plans",
    })
    test_step("9", "9.2", "查看随访计划成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 9.3 随访工作站
    print("\n--- 9.3 随访工作站任务 ---")
    r = call_tool(tools, "query_workstation_tasks", {})
    test_step("9", "9.3", "查询工作站任务成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 10：风险评估与控制率 ==========
def test_stage_10():
    print("\n" + "=" * 60)
    print("阶段 10：风险评估与控制率")
    print("=" * 60)

    report_tools = {t.name: t for t in reg_report_goal(db, PATIENT_ID)}
    alert_tools = {t.name: t for t in reg_alert(db, PATIENT_ID)}

    # 10.1 健康风险评估
    print("\n--- 10.1 健康风险评估 ---")
    r = call_tool(report_tools, "assess_health_risk", {})
    test_step("10", "10.1", "风险评估成功", r,
              lambda r: ("error" not in r, str(r)[:150]))

    # 10.2 控制率评估
    print("\n--- 10.2 控制率评估 ---")
    r = call_tool(alert_tools, "evaluate_control_rate", {
        "period_type": "monthly",
    })
    test_step("10", "10.2", "控制率评估成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 阶段 11：知识库 ==========
def test_stage_11():
    print("\n" + "=" * 60)
    print("阶段 11：导航与知识库")
    print("=" * 60)

    tools = {t.name: t for t in reg_knowledge(db, PATIENT_ID)}

    # 11.2 知识库搜索
    print("\n--- 11.2 知识库搜索 ---")
    r = call_tool(tools, "search_knowledge", {
        "query": "糖尿病饮食",
    })
    test_step("11", "11.2", "知识库搜索成功", r,
              lambda r: ("error" not in r, str(r)[:150]))


# ========== 主测试入口 ==========
if __name__ == "__main__":
    print("=" * 60)
    print("AI助手完整流程演示脚本 - 自动化测试")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    try:
        test_stage_1()
        test_stage_2()
        test_stage_3()
        test_stage_4()
        test_stage_5()
        test_stage_6()
        test_stage_7()
        test_stage_8()
        test_stage_9()
        test_stage_10()
        test_stage_11()
    except Exception as e:
        print(f"\n💥 测试中断: {e}")
        import traceback
        traceback.print_exc()

    # ========== 汇总 ==========
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    passed = sum(1 for r in RESULTS if r["passed"])
    failed = sum(1 for r in RESULTS if not r["passed"])
    total = len(RESULTS)

    print(f"\n总计: {total} 项测试")
    print(f"通过: {passed} ✅")
    print(f"失败: {failed} ❌")

    if failed > 0:
        print(f"\n失败项:")
        for r in RESULTS:
            if not r["passed"]:
                print(f"  ❌ [{r['step']}] {r['desc']} — {r['detail']}")

    print(f"\n测试结果: {passed} 通过 / {failed} 失败 / {total} 总计")
    if failed == 0:
        print("全部通过！完整流程已验证。")

    sys.exit(0 if failed == 0 else 1)
