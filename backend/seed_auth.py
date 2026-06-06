"""种子数据 - 角色 / admin账号 / 完整菜单树 / 角色-菜单分配

用法:  cd backend && python seed_auth.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from app.database.base import SessionLocal, init_db
from app.models.auth import SysUser, SysRole, SysMenu, sys_role_menu
from app.models.agent_tool import AgentToolGroup, AgentTool, AgentSkill
from app.core.security import hash_password


def seed():
    init_db()
    db = SessionLocal()

    # ── 1. 角色 ──
    roles_data = [
        ("admin",           "系统管理员",  "拥有所有权限"),
        ("doctor",          "医生",       "慢病诊治、随访、干预方案"),
        ("nutritionist",    "营养师",     "饮食指导、运动管理"),
        ("health_manager",  "健康管理师",  "健康宣教、设备管理、随访"),
    ]
    role_map = {}
    for code, name, desc in roles_data:
        role = db.query(SysRole).filter(SysRole.code == code).first()
        if not role:
            role = SysRole(code=code, name=name, description=desc)
            db.add(role)
            db.flush()
        role_map[code] = role

    # ── 2. admin 账号 ──
    admin_user = db.query(SysUser).filter(SysUser.username == "admin").first()
    if not admin_user:
        admin_user = SysUser(
            username="admin",
            password_hash=hash_password("admin123"),
            name="超级管理员",
        )
        admin_user.roles = [role_map["admin"]]
        db.add(admin_user)

    # 创建演示医生账号
    doctor_user = db.query(SysUser).filter(SysUser.username == "doctor").first()
    if not doctor_user:
        doctor_user = SysUser(
            username="doctor",
            password_hash=hash_password("doctor123"),
            name="张医生",
        )
        doctor_user.roles = [role_map["doctor"]]
        db.add(doctor_user)

    db.flush()

    # ── 3. 菜单树 ──
    # (parent_key, name, path, component, icon, menu_type, sort_order, key)
    # menu_type: 0=目录  1=菜单
    menus_data = [
        # ---- 顶级菜单 ----
        (None,   "首页",         "/home",            "views/home/Index.vue",    "HomeFilled",      1, 1,   "home"),
        # AI助手已改为全局悬浮球，/chat 路由保留供全屏模式使用

        # ---- 健康管理系统(目录) ----
        (None,   "健康管理系统",  None,               None,                      "FirstAidKit",     0, 3,   "health_sys"),

        # ---- 健康管理(子目录) ----
        ("health_sys", "健康管理",    None,           None,                      "Heart",           0, 1,   "health_mgmt"),

        ("health_mgmt", "患者管理",       "/patient-mgmt",      "views/PatientManagement.vue",       "UserFilled",      1, 0,   "patient_mgmt"),
        ("health_mgmt", "体检档案管理",   "/exam-archive",      "views/health/ExamArchive.vue",      "Document",        1, 1,   "exam_archive"),
        ("health_mgmt", "重点人群分类管理", "/key-population",   "views/health/KeyPopulation.vue",    "User",            1, 2,   "key_population"),
        ("health_mgmt", "运动管理",       "/exercise-mgmt",     "views/health/ExerciseMgmt.vue",     "Football",        1, 3,   "exercise_mgmt"),
        ("health_mgmt", "饮食指导",       "/diet-guide",        "views/health/DietGuide.vue",        "Bowl",            1, 4,   "diet_guide"),
        ("health_mgmt", "慢病规范诊治",   "/chronic-treatment", "views/health/ChronicTreatment.vue", "FirstAidKit",     1, 5,   "chronic_treatment"),
        ("health_mgmt", "中医治未病指导", "/tcm-preventive",    "views/health/TcmPreventive.vue",    "Sunrise",         1, 6,   "tcm_preventive"),
        ("health_mgmt", "心理健康指导",   "/mental-health",     "views/health/MentalHealth.vue",     "Sunny",           1, 7,   "mental_health"),
        ("health_mgmt", "智能推送",       "/smart-push",        "views/health/SmartPush.vue",        "Promotion",       1, 8,   "smart_push"),
        ("health_mgmt", "报告解读",       "/report-interpret",  "views/health/ReportInterpret.vue",  "DataAnalysis",    1, 9,   "report_interpret"),
        ("health_mgmt", "健康宣教",       "/health-edu",        "views/Education.vue",               "Reading",         1, 10,  "health_edu"),
        ("health_mgmt", "疾病宣教库",     "/disease-edu-lib",   "views/health/DiseaseEduLib.vue",    "FolderOpened",    1, 11,  "disease_edu_lib"),
        ("health_mgmt", "自定义宣教库",   "/custom-edu-lib",    "views/health/CustomEduLib.vue",     "FolderAdd",       1, 12,  "custom_edu_lib"),
        ("health_mgmt", "健康数据",       "/health-data",       "views/HealthData.vue",              "DataLine",        1, 13,  "health_data"),
        ("health_mgmt", "设备管理",       "/device-mgmt",       "views/Devices.vue",                 "Monitor",         1, 14,  "device_mgmt"),
        ("health_mgmt", "健康目标",       "/health-goal",       "views/HealthGoal.vue",              "Flag",            1, 15,  "health_goal"),
        ("health_mgmt", "预警中心",       "/alerts",            "views/Alerts.vue",                  "Bell",            1, 16,  "alerts"),
        ("health_mgmt", "效果评估",       "/evaluation",        "views/Evaluation.vue",              "TrendCharts",     1, 17,  "evaluation"),
        ("health_mgmt", "健康概览",       "/dashboard",         "views/Dashboard.vue",               "DataAnalysis",    1, 18,  "dashboard"),
        ("health_mgmt", "慢病建档",       "/patient-profile",   "views/PatientProfile.vue",          "Tickets",         1, 19,  "patient_profile"),
        ("health_mgmt", "干预方案",       "/intervention",      "views/Intervention.vue",            "EditPen",         1, 20,  "intervention"),
        ("health_mgmt", "健康报告",       "/health-report",     "views/HealthReport.vue",            "Notebook",        1, 21,  "health_report"),
        ("health_mgmt", "问卷管理",       "/questionnaire",     "views/health/QuestionnaireManage.vue", "Tickets",      1, 22,  "questionnaire"),
        ("health_mgmt", "知识库",         "/knowledge-base",    "views/health/KnowledgeBase.vue",    "Collection",      1, 23,  "knowledge_base"),
        ("health_mgmt", "批量消息",       "/batch-message",     "views/health/BatchMessage.vue",     "Message",         1, 24,  "batch_message"),
        ("health_mgmt", "满意度调查",     "/satisfaction",       "views/health/SatisfactionSurvey.vue","Star",           1, 25,  "satisfaction"),
        ("health_mgmt", "患者标签管理",   "/patient-tag",       "views/patient/PatientTagManage.vue","PriceTag",        1, 26,  "patient_tag"),
        ("health_mgmt", "黑名单管理",     "/blacklist",         "views/patient/BlacklistManage.vue", "CircleClose",     1, 27,  "blacklist"),
        ("health_mgmt", "健康管理工作台", "/health-workstation", "views/health/HealthWorkstation.vue", "Platform",      1, 28,  "health_workstation"),

        # ---- 健康地图(子目录) ----
        ("health_sys", "健康地图",    None,               None,                      "MapLocation",     0, 2,   "health_map"),

        ("health_map", "健康地图",       "/risk-map",          "views/map/RiskMap.vue",             "MapLocation",     1, 1,   "risk_map"),
        ("health_map", "数据监控大屏",   "/monitor-screen",    "views/map/MonitorScreen.vue",       "DataBoard",       1, 2,   "monitor_screen"),
        ("health_map", "统计报表",       "/stats-report",      "views/map/StatsReport.vue",         "PieChart",        1, 3,   "stats_report"),
        ("health_map", "绩效统计",       "/performance",       "views/map/PerformanceDashboard.vue","Histogram",       1, 4,   "performance"),

        # ---- 随访系统(目录) ----
        (None,   "随访系统",     None,               None,                      "Notebook",        0, 4,   "followup_sys"),

        ("followup_sys", "随访任务设置",   "/followup-task",     "views/followup/TaskConfig.vue",     "SetUp",           1, 1,   "followup_task"),
        ("followup_sys", "工作量看板",     "/workload-board",    "views/followup/WorkloadBoard.vue",  "Odometer",        1, 2,   "workload_board"),
        ("followup_sys", "随访工作台",     "/workstation",       "views/followup/Workstation.vue",    "Platform",        1, 3,   "workstation"),
        ("followup_sys", "随访记录",       "/followup-records",  "views/FollowUp.vue",                "List",            1, 4,   "followup_records"),
        ("followup_sys", "随访统计",       "/followup-stats",    "views/followup/FollowUpStats.vue",  "Histogram",       1, 5,   "followup_stats"),
        ("followup_sys", "随访路径编辑",   "/followup-path",     "views/followup/FollowUpPathEditor.vue", "Share",       1, 6,   "followup_path"),
        ("followup_sys", "门诊患者",       "/outpatient-patient", "views/followup/OutpatientManage.vue", "User",        1, 7,   "outpatient_patient"),
        ("followup_sys", "住院患者",       "/inpatient-patient",  "views/followup/InpatientManage.vue",  "House",       1, 8,   "inpatient_patient"),

        # ---- 系统管理(目录) ----
        (None,   "系统管理",     None,               None,                      "Setting",         0, 5,   "sys_mgmt"),

        ("sys_mgmt", "用户管理",       "/sys-user",     "views/system/UserManage.vue",       "UserFilled",  1, 1,   "sys_user"),
        ("sys_mgmt", "角色管理",       "/sys-role",     "views/system/RoleManage.vue",       "Avatar",      1, 2,   "sys_role"),
        ("sys_mgmt", "菜单管理",       "/sys-menu",     "views/system/MenuManage.vue",       "Menu",        1, 3,   "sys_menu"),
        ("sys_mgmt", "Agent工具管理",  "/agent-tool",   "views/system/AgentToolManage.vue",  "SetUp",       1, 4,   "agent_tool"),
        ("sys_mgmt", "Agent统计",      "/agent-stats",  "views/admin/AgentStatsDashboard.vue", "DataAnalysis", 1, 5, "agent_stats"),
        ("sys_mgmt", "审计日志",       "/agent-audit",  "views/admin/AgentAuditLog.vue",     "Document",    1, 6,   "agent_audit"),
    ]

    # 清空旧菜单
    db.execute(sys_role_menu.delete())
    db.query(SysMenu).delete()
    db.flush()

    menu_map = {}  # key -> SysMenu id
    for parent_key, name, path, component, icon, menu_type, sort_order, key in menus_data:
        parent_id = menu_map.get(parent_key, 0) if parent_key else 0
        menu = SysMenu(
            parent_id=parent_id,
            name=name,
            path=path,
            component=component,
            icon=icon,
            menu_type=menu_type,
            sort_order=sort_order,
        )
        db.add(menu)
        db.flush()
        menu_map[key] = menu.id

    # ── 4. 角色-菜单分配 ──
    all_menu_ids = list(menu_map.values())

    # admin 拥有全部菜单(实际通过代码判断，这里也写入以便回退)
    for mid in all_menu_ids:
        db.execute(sys_role_menu.insert().values(role_id=role_map["admin"].id, menu_id=mid))

    # 系统管理菜单ID列表（仅admin可见）
    sys_menu_ids = {menu_map[k] for k in ("sys_mgmt", "sys_user", "sys_role", "sys_menu", "agent_tool")}

    # doctor / nutritionist / health_manager 拥有除系统管理外的所有菜单
    for role_code in ("doctor", "nutritionist", "health_manager"):
        for mid in all_menu_ids:
            if mid not in sys_menu_ids:
                db.execute(sys_role_menu.insert().values(role_id=role_map[role_code].id, menu_id=mid))

    db.commit()

    # ── 5. Agent 工具分组和工具种子数据 ──
    groups_seed = [
        # (code, name, description, icon, is_universal, sort_order)
        ("health_data",        "健康数据",  "血糖、血压、体重等健康指标的查询、记录和分析",      "DataLine",    False, 1),
        ("medication",         "用药管理",  "药物管理、服药记录和依从性检查",                    "FirstAidKit", False, 2),
        ("lifestyle",          "生活方式",  "饮食记录分析、运动记录和影响评估",                  "Food",        False, 3),
        ("profile_followup",   "档案随访",  "患者档案、并发症、随访计划和设备管理",              "User",        False, 4),
        ("alert_intervention", "预警干预",  "健康预警、干预方案、宣教推送、目标管理和效果评估",  "Bell",        False, 5),
        ("system",             "系统管理",  "人群统计和系统用户管理",                            "Setting",     False, 6),
        ("universal",          "通用工具",  "知识库检索、页面导航、提醒创建等始终加载的工具",    "Tools",       True,  0),
        ("questionnaire",      "问卷管理",  "问卷创建、分发、回收和统计分析",                    "Tickets",     False, 7),
        ("knowledge",          "知识库",    "文章搜索、推荐和管理",                              "Collection",  False, 8),
        ("messaging",          "消息推送",  "短信、批量消息和模板管理",                           "Message",     False, 9),
        ("blacklist_mgmt",     "黑名单",    "黑名单检查、添加和移除",                            "CircleClose", False, 10),
        ("patient_tag_mgmt",   "患者标签",  "标签管理、筛选和患者画像",                          "PriceTag",    False, 11),
        ("satisfaction_mgmt",  "满意度",    "满意度调查创建、分发和结果分析",                     "Star",        False, 12),
        ("performance_mgmt",   "绩效统计",  "绩效指标查询和报告生成",                            "Histogram",   False, 13),
    ]

    group_id_map = {}
    for code, name, desc, icon, is_uni, sort_o in groups_seed:
        grp = db.query(AgentToolGroup).filter(AgentToolGroup.code == code).first()
        if not grp:
            grp = AgentToolGroup(code=code, name=name, description=desc, icon=icon,
                                 is_universal=is_uni, sort_order=sort_o)
            db.add(grp)
            db.flush()
        group_id_map[code] = grp.id

    tools_seed = [
        # (name, display_name, description, group_code, sort_order)
        # ---- 健康数据 ----
        ("query_health_data",       "查询健康数据",     "查询用户的血糖、血压、体重等健康数据",                    "health_data", 1),
        ("analyze_health_trend",    "分析健康趋势",     "分析健康数据的变化趋势，生成统计摘要",                    "health_data", 2),
        ("record_health_data",      "记录健康数据",     "录入血糖、血压、体重等健康测量数据",                      "health_data", 3),
        ("calculate_health_metrics","计算健康指标",     "计算BMI、血压分级、血糖控制等级等衍生指标",               "health_data", 4),
        ("get_dashboard_summary",   "获取健康概览",     "获取用户健康仪表盘的汇总数据",                           "health_data", 5),
        # ---- 用药管理 ----
        ("manage_medication",       "管理药物",         "新增、修改、停用药物方案",                               "medication",  1),
        ("log_medication",          "记录服药",         "记录患者的服药情况",                                     "medication",  2),
        ("check_medication_adherence","检查服药依从性", "统计服药依从性和漏服情况",                                "medication",  3),
        # ---- 生活方式 ----
        ("log_diet",                "记录饮食",         "记录患者的饮食摄入信息",                                 "lifestyle",   1),
        ("analyze_diet",            "分析饮食",         "分析饮食结构和营养摄入",                                 "lifestyle",   2),
        ("log_exercise",            "记录运动",         "记录患者的运动锻炼信息",                                 "lifestyle",   3),
        ("analyze_exercise_impact", "分析运动影响",     "分析运动对健康指标的影响",                               "lifestyle",   4),
        # ---- 档案随访 ----
        ("get_patient_profile",     "获取患者档案",     "获取患者的慢病档案和基本信息",                           "profile_followup", 1),
        ("manage_patient_profile",  "管理患者档案",     "创建或更新患者慢病档案",                                 "profile_followup", 2),
        ("manage_complication",     "管理并发症",       "记录和查询患者的并发症信息",                             "profile_followup", 3),
        ("manage_follow_up",        "管理随访",         "创建随访计划、记录随访结果",                             "profile_followup", 4),
        ("manage_device",           "管理设备",         "绑定、解绑和查询健康监测设备",                           "profile_followup", 5),
        # ---- 预警干预 ----
        ("check_alerts",            "查看预警",         "查询用户的健康预警信息",                                 "alert_intervention", 1),
        ("manage_alert_rules",      "管理预警规则",     "创建和管理个性化预警规则",                               "alert_intervention", 2),
        ("handle_alert",            "处理预警",         "标记已读、处理预警事件",                                 "alert_intervention", 3),
        ("generate_intervention_plan","生成干预方案",   "AI生成个性化健康干预方案",                               "alert_intervention", 4),
        ("push_health_education",   "推送健康宣教",     "向患者推送针对性的健康教育内容",                         "alert_intervention", 5),
        ("query_health_education",  "查询健康宣教",     "查询患者收到的健康宣教记录",                             "alert_intervention", 6),
        ("generate_health_report",  "生成健康报告",     "生成周报、月报等综合健康报告",                           "alert_intervention", 7),
        ("manage_health_goal",      "管理健康目标",     "创建和管理患者的健康管理目标",                           "alert_intervention", 8),
        ("evaluate_goal_progress",  "评估目标进度",     "评估健康目标的完成进度",                                 "alert_intervention", 9),
        ("assess_health_risk",      "评估健康风险",     "综合评估患者的健康风险等级",                             "alert_intervention", 10),
        ("evaluate_control_rate",   "评估控制达标率",   "评估血糖、血压等指标的控制达标情况",                     "alert_intervention", 11),
        # ---- 系统管理 ----
        ("get_population_stats",    "获取人群统计",     "获取管理人群的统计数据",                                 "system", 1),
        ("manage_sys_users",        "管理系统用户",     "管理系统用户账号和角色",                                 "system", 2),
        # ---- 通用工具 ----
        ("search_knowledge",        "搜索知识库",       "在慢病管理知识库中搜索相关知识",                         "universal", 1),
        ("navigate_to_page",        "导航到页面",       "在前端应用中导航到指定页面",                             "universal", 2),
        ("create_reminder",         "创建提醒",         "为患者创建服药、复诊、测量等提醒",                       "universal", 3),
        # ---- 问卷管理 ----
        ("create_questionnaire",     "创建问卷",          "创建新的问卷模板",                                      "questionnaire", 1),
        ("list_questionnaires",      "查询问卷列表",      "查询已创建的问卷",                                      "questionnaire", 2),
        ("distribute_questionnaire", "分发问卷",          "将问卷分发给指定患者",                                  "questionnaire", 3),
        ("get_questionnaire_results","获取问卷统计",      "获取问卷回收统计和分析",                                "questionnaire", 4),
        # ---- 知识库 ----
        ("search_knowledge_articles","搜索知识文章",      "在知识库中搜索相关文章",                                "knowledge", 1),
        ("recommend_articles",       "推荐文章",          "基于患者病种推荐健康科普文章",                          "knowledge", 2),
        ("get_article_detail",       "获取文章详情",      "获取知识库文章的详细内容",                              "knowledge", 3),
        # ---- 消息推送 ----
        ("send_sms_message",         "发送短信",          "向指定患者发送短信消息",                                "messaging", 1),
        ("send_batch_message",       "发送批量消息",      "创建批量消息任务向多个患者发送消息",                    "messaging", 2),
        # ---- 黑名单 ----
        ("check_blacklist",          "检查黑名单",        "检查患者是否在黑名单中",                                "blacklist_mgmt", 1),
        ("add_to_blacklist",         "加入黑名单",        "将患者加入黑名单",                                      "blacklist_mgmt", 2),
        ("remove_from_blacklist",    "移出黑名单",        "将患者从黑名单移出",                                    "blacklist_mgmt", 3),
        # ---- 患者标签 ----
        ("manage_patient_tags",      "管理患者标签",      "为患者添加或移除标签",                                  "patient_tag_mgmt", 1),
        ("filter_patients_by_tag",   "按标签筛选患者",    "根据标签筛选患者列表",                                  "patient_tag_mgmt", 2),
        ("get_patient_portrait",     "获取患者画像",      "获取患者的标签画像和综合信息",                          "patient_tag_mgmt", 3),
        # ---- 满意度 ----
        ("create_satisfaction_survey","创建满意度调查",    "创建满意度调查活动",                                    "satisfaction_mgmt", 1),
        ("get_satisfaction_results", "获取满意度结果",     "获取满意度调查统计结果",                                "satisfaction_mgmt", 2),
        # ---- 绩效 ----
        ("query_performance_metrics","查询绩效指标",      "查询员工绩效统计数据",                                  "performance_mgmt", 1),
        ("generate_performance_report","生成绩效报告",    "生成指定周期的绩效报告",                                "performance_mgmt", 2),
    ]

    tool_count = 0
    for name, display_name, desc, group_code, sort_o in tools_seed:
        existing = db.query(AgentTool).filter(AgentTool.name == name).first()
        if not existing:
            t = AgentTool(
                name=name,
                display_name=display_name,
                description=desc,
                group_id=group_id_map.get(group_code),
                sort_order=sort_o,
            )
            db.add(t)
            tool_count += 1

    db.commit()

    # ── 6. Agent Skills 种子数据 ──
    skills_seed = [
        # (code, name, description, icon, system_prompt, guidance_text, group_codes, is_universal, sort_order)
        (
            "questionnaire_designer",
            "问卷设计助手",
            "帮助设计和创建问卷，包括题目编排、评分规则和跳转逻辑",
            "Tickets",
            "你是问卷设计专家，帮助医护人员设计科学的随访问卷、满意度调查和健康评估量表。",
            "请考虑：1)题目的医学相关性 2)评分标准的合理性 3)作答时间控制在10分钟内 4)关键指标的覆盖度",
            ["questionnaire"],
            False,
            1,
        ),
        (
            "knowledge_recommender",
            "知识推荐",
            "根据患者病种和健康状况推荐适合的健康科普文章",
            "Collection",
            "你是健康知识推荐助手，根据患者的疾病类型、当前指标和关注点，推荐最相关的科普文章。",
            "推荐时考虑：1)患者病种匹配 2)当前健康问题相关性 3)阅读难度适当 4)内容时效性",
            ["knowledge"],
            False,
            2,
        ),
        (
            "satisfaction_analyst",
            "满意度分析",
            "分析满意度调查结果，发现服务改进点",
            "Star",
            "你是满意度分析专家，帮助分析患者满意度调查数据，发现服务短板和改进方向。",
            "分析维度：1)各维度得分分布 2)低分项原因分析 3)与历史趋势对比 4)可落地的改进建议",
            ["satisfaction_mgmt", "performance_mgmt"],
            False,
            3,
        ),
        (
            "performance_reporter",
            "绩效报告",
            "生成员工绩效报告，分析工作量和服务质量",
            "Histogram",
            "你是绩效分析助手，帮助生成和解读员工绩效报告，提供公平客观的评估分析。",
            "报告要点：1)量化指标（随访完成率、通话时长等）2)质量指标（患者满意度、指标达标率）3)与团队平均对比 4)改进建议",
            ["performance_mgmt", "system"],
            False,
            4,
        ),
    ]

    skill_count = 0
    for code, name, desc, icon, sys_prompt, guidance, grp_codes, is_uni, sort_o in skills_seed:
        existing = db.query(AgentSkill).filter(AgentSkill.code == code).first()
        if not existing:
            skill = AgentSkill(
                code=code,
                name=name,
                description=desc,
                icon=icon,
                system_prompt=sys_prompt,
                guidance_text=guidance,
                group_codes=grp_codes,
                is_universal=is_uni,
                sort_order=sort_o,
            )
            db.add(skill)
            skill_count += 1

    db.commit()
    db.close()

    print("=== 种子数据初始化完成 ===")
    print(f"  角色: {len(roles_data)} 个")
    print(f"  菜单: {len(menus_data)} 条")
    print(f"  工具组: {len(groups_seed)} 个")
    print(f"  工具: {len(tools_seed)} 个 (新增 {tool_count})")
    print(f"  技能: {len(skills_seed)} 个 (新增 {skill_count})")
    print(f"  账号: admin/admin123, doctor/doctor123")


if __name__ == "__main__":
    seed()
