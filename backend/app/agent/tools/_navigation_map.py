"""页面路由映射 & 导航建议"""

from typing import Optional, Dict, List

# ========== 页面路由映射（标准化命名 module.action） ==========
PAGE_ROUTES_MAP = {
    # 标准化命名
    "home":                   {"path": "/home",                "title": "首页"},
    "patient.list":           {"path": "/patient-mgmt",        "title": "患者管理",
                               "supported_params": {"keyword": "搜索姓名/手机/身份证", "disease_type": "病种: diabetes/hypertension/both"}},
    "patient.profile":        {"path": "/patient-profile",     "title": "慢病建档",
                               "supported_params": {"patient_id": "患者ID"}},
    "patient.tag":            {"path": "/patient-tag",         "title": "患者标签"},
    "health.dashboard":       {"path": "/dashboard",           "title": "健康概览"},
    "health.data":            {"path": "/health-data",         "title": "健康数据",
                               "supported_params": {"patient_id": "患者ID", "tab": "标签页: glucose/pressure/weight/medication/diet/exercise",
                                                    "action": "操作: add_glucose/add_pressure/add_weight/add_med/add_diet/add_exercise"}},
    "health.report":          {"path": "/health-report",       "title": "健康报告",
                               "supported_params": {"patient_id": "患者ID"}},
    "health.goal":            {"path": "/health-goal",         "title": "健康目标",
                               "supported_params": {"patient_id": "患者ID"}},
    "health.edu":             {"path": "/health-edu",          "title": "健康宣教",
                               "supported_params": {"patient_id": "患者ID"}},
    "health.exercise":        {"path": "/exercise-mgmt",       "title": "运动管理"},
    "health.diet":            {"path": "/diet-guide",          "title": "饮食指导",
                               "supported_params": {"tab": "标签页: plans/analysis"}},
    "alert.list":             {"path": "/alerts",              "title": "预警中心",
                               "supported_params": {"tab": "标签页: all/unread/emergency/handled"}},
    "alert.evaluation":       {"path": "/evaluation",          "title": "效果评估",
                               "supported_params": {"patient_id": "患者ID", "tab": "标签页: individual/kpi"}},
    "alert.intervention":     {"path": "/intervention",        "title": "干预方案",
                               "supported_params": {"patient_id": "患者ID"}},
    "device.list":            {"path": "/device-mgmt",         "title": "设备管理",
                               "supported_params": {"patient_id": "患者ID"}},
    "followup.records":       {"path": "/followup-records",    "title": "随访记录",
                               "supported_params": {"patient_id": "患者ID", "tab": "标签页: plans/records",
                                                    "action": "操作: create_plan/create_record"}},
    "followup.task":          {"path": "/followup-task",       "title": "随访任务设置"},
    "followup.workload":      {"path": "/workload-board",      "title": "工作量看板"},
    "followup.workstation":   {"path": "/workstation",         "title": "工作台",
                               "supported_params": {"keyword": "搜索患者姓名", "status": "状态: 待处理/已完成"}},
    "followup.trace":         {"path": "/followup-trace",      "title": "随访溯源"},
    "followup.stats":         {"path": "/followup-stats",      "title": "随访统计",
                               "supported_params": {"tab": "标签页: trend/distribution/ranking"}},
    "followup.path":          {"path": "/followup-path-editor","title": "随访路径编辑"},
    "followup.call":          {"path": "/cloud-call",          "title": "云呼叫服务"},
    "exam.archive":           {"path": "/exam-archive",        "title": "体检档案管理",
                               "supported_params": {"keyword": "搜索姓名/报告号",
                                                    "action": "操作: view_detail(搜索后自动打开第一条详情)"}},
    "population.key":         {"path": "/key-population",      "title": "重点人群分类管理"},
    "treatment.chronic":      {"path": "/chronic-treatment",   "title": "慢病规范诊治"},
    "treatment.tcm":          {"path": "/tcm-preventive",      "title": "中医治未病指导"},
    "treatment.mental":       {"path": "/mental-health",       "title": "心理健康指导"},
    "push.smart":             {"path": "/smart-push",          "title": "智能推送"},
    "report.interpret":       {"path": "/report-interpret",    "title": "报告解读"},
    "edu.disease":            {"path": "/disease-edu-lib",     "title": "疾病宣教库"},
    "edu.custom":             {"path": "/custom-edu-lib",      "title": "自定义宣教库"},
    "map.risk":               {"path": "/risk-map",            "title": "健康地图"},
    "monitor.screen":         {"path": "/monitor-screen",      "title": "数据监控大屏"},
    "stats.report":           {"path": "/stats-report",        "title": "统计报表"},
    "questionnaire.list":     {"path": "/questionnaire-manage","title": "问卷管理",
                               "supported_params": {"type": "类型: followup/satisfaction/screening/assessment",
                                                    "status": "状态: draft/published/disabled",
                                                    "action": "操作: create"}},
    "knowledge.list":         {"path": "/knowledge-base",      "title": "知识库",
                               "supported_params": {"keyword": "搜索文章标题/关键词", "disease_type": "病种: diabetes/hypertension/both",
                                                    "action": "操作: create"}},
    "message.batch":          {"path": "/batch-message",       "title": "批量消息",
                               "supported_params": {"tab": "标签页: jobs/templates",
                                                    "action": "操作: create_job/create_template"}},
    "satisfaction.list":      {"path": "/satisfaction-survey",  "title": "满意度调查",
                               "supported_params": {"action": "操作: create"}},
    "performance.dashboard":  {"path": "/performance-dashboard","title": "绩效统计"},
    "system.user":            {"path": "/sys-user",            "title": "用户管理"},
    "system.role":            {"path": "/sys-role",            "title": "角色管理"},
    "system.menu":            {"path": "/sys-menu",            "title": "菜单管理"},
    "chat.fullscreen":        {"path": "/chat",                "title": "AI全屏对话"},
    "blacklist.list":         {"path": "/blacklist",           "title": "黑名单管理",
                               "supported_params": {"keyword": "搜索患者姓名/ID", "type": "类型: all/death/lost_contact/refused",
                                                    "action": "操作: add"}},
}

# 向后兼容别名（旧 key → 新 key）
ROUTE_ALIASES = {
    "patient_mgmt": "patient.list",
    "patient_profile": "patient.profile",
    "patient_tag": "patient.tag",
    "dashboard": "health.dashboard",
    "health_data": "health.data",
    "health_report": "health.report",
    "health_goal": "health.goal",
    "health_edu": "health.edu",
    "exercise_mgmt": "health.exercise",
    "diet_guide": "health.diet",
    "alerts": "alert.list",
    "evaluation": "alert.evaluation",
    "intervention": "alert.intervention",
    "device_mgmt": "device.list",
    "followup_records": "followup.records",
    "followup_task": "followup.task",
    "workload_board": "followup.workload",
    "workstation": "followup.workstation",
    "followup_trace": "followup.trace",
    "followup_stats": "followup.stats",
    "followup_path": "followup.path",
    "cloud_call": "followup.call",
    "exam_archive": "exam.archive",
    "key_population": "population.key",
    "chronic_treatment": "treatment.chronic",
    "tcm_preventive": "treatment.tcm",
    "mental_health": "treatment.mental",
    "smart_push": "push.smart",
    "report_interpret": "report.interpret",
    "disease_edu_lib": "edu.disease",
    "custom_edu_lib": "edu.custom",
    "risk_map": "map.risk",
    "monitor_screen": "monitor.screen",
    "stats_report": "stats.report",
    "questionnaire": "questionnaire.list",
    "knowledge_base": "knowledge.list",
    "batch_message": "message.batch",
    "satisfaction": "satisfaction.list",
    "performance": "performance.dashboard",
    "sys_user": "system.user",
    "sys_role": "system.role",
    "sys_menu": "system.menu",
    "chat": "chat.fullscreen",
    "blacklist": "blacklist.list",
    "home": "home",
}

# path → page key 反向映射
_PATH_TO_PAGE = {v["path"]: k for k, v in PAGE_ROUTES_MAP.items()}

# 导航推荐下一步
PAGE_SUGGESTIONS = {
    "patient.profile": [
        {"page": "exam.archive", "label": "录入体检档案"},
        {"page": "health.data", "label": "查看健康数据"},
        {"page": "followup.records", "label": "新建随访"},
    ],
    "health.dashboard": [
        {"page": "health.data", "label": "查看健康数据"},
        {"page": "health.report", "label": "生成健康报告"},
        {"page": "alert.list", "label": "查看预警"},
    ],
    "health.data": [
        {"page": "health.report", "label": "生成报告"},
        {"page": "health.goal", "label": "设定目标"},
        {"page": "alert.evaluation", "label": "效果评估"},
    ],
    "exam.archive": [
        {"page": "health.data", "label": "查看健康数据"},
        {"page": "followup.records", "label": "安排随访"},
        {"page": "alert.intervention", "label": "制定干预方案"},
    ],
    "followup.records": [
        {"page": "health.data", "label": "查看健康数据"},
        {"page": "alert.intervention", "label": "调整干预方案"},
        {"page": "health.edu", "label": "发送宣教"},
    ],
    "alert.list": [
        {"page": "health.data", "label": "查看健康数据"},
        {"page": "followup.records", "label": "安排随访"},
        {"page": "alert.intervention", "label": "干预方案"},
    ],
    "alert.intervention": [
        {"page": "health.goal", "label": "设定目标"},
        {"page": "followup.records", "label": "安排随访"},
        {"page": "alert.evaluation", "label": "效果评估"},
    ],
    "health.goal": [
        {"page": "health.data", "label": "查看数据"},
        {"page": "alert.evaluation", "label": "效果评估"},
        {"page": "health.exercise", "label": "运动计划"},
    ],
    "health.edu": [
        {"page": "followup.records", "label": "安排随访"},
        {"page": "health.goal", "label": "设定目标"},
    ],
    "health.exercise": [
        {"page": "health.diet", "label": "饮食指导"},
        {"page": "health.goal", "label": "健康目标"},
        {"page": "health.data", "label": "查看数据"},
    ],
    "health.diet": [
        {"page": "health.exercise", "label": "运动管理"},
        {"page": "health.goal", "label": "健康目标"},
    ],
    "alert.evaluation": [
        {"page": "alert.intervention", "label": "调整方案"},
        {"page": "health.report", "label": "生成报告"},
        {"page": "followup.records", "label": "安排随访"},
    ],
    "device.list": [
        {"page": "health.data", "label": "查看数据"},
        {"page": "alert.list", "label": "预警设置"},
    ],
    "patient.list": [
        {"page": "patient.profile", "label": "患者建档"},
        {"page": "health.dashboard", "label": "健康概览"},
    ],
}


def resolve_page(page_key: str) -> Optional[Dict]:
    """解析页面 key（支持新旧格式）"""
    if page_key in PAGE_ROUTES_MAP:
        return PAGE_ROUTES_MAP[page_key]
    alias = ROUTE_ALIASES.get(page_key)
    if alias:
        return PAGE_ROUTES_MAP.get(alias)
    return None


def resolve_nav_suggestions(path: str) -> list:
    """根据导航目标 path 解析推荐下一步操作列表"""
    page_key = _PATH_TO_PAGE.get(path)
    if not page_key:
        return []
    suggestions = []
    for s in PAGE_SUGGESTIONS.get(page_key, []):
        info = PAGE_ROUTES_MAP.get(s["page"])
        if info:
            suggestions.append({"path": info["path"], "title": info["title"], "label": s["label"]})
    return suggestions


def get_all_page_keys() -> List[str]:
    """获取所有可用的页面 key（包括别名）"""
    keys = list(PAGE_ROUTES_MAP.keys())
    keys.extend(ROUTE_ALIASES.keys())
    return keys
