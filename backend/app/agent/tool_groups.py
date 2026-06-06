"""工具分组定义，配合意图路由按需加载工具"""

from typing import List, Optional, Set
from sqlalchemy.orm import Session

# 工具分组：每组对应一类意图场景（代码级默认值，数据库可覆盖）
TOOL_GROUPS = {
    "health_data": [
        "query_health_data",
        "analyze_health_trend",
        "record_health_data",
        "calculate_health_metrics",
        "get_dashboard_summary",
    ],
    "medication": [
        "manage_medication",
        "log_medication",
        "check_medication_adherence",
    ],
    "lifestyle": [
        "log_diet",
        "analyze_diet",
        "log_exercise",
        "analyze_exercise_impact",
    ],
    "profile_followup": [
        "get_patient_profile",
        "manage_patient_profile",
        "start_patient_enrollment",
        "manage_complication",
        "manage_follow_up",
        "manage_device",
        "manage_encounter",
    ],
    "alert_intervention": [
        "check_alerts",
        "manage_alert_rules",
        "handle_alert",
        "generate_intervention_plan",
        "push_health_education",
        "query_health_education",
        "generate_health_report",
        "manage_health_goal",
        "evaluate_goal_progress",
        "assess_health_risk",
        "evaluate_control_rate",
    ],
    "system": [
        "get_population_stats",
        "manage_sys_users",
    ],
    "exam_followup": [
        "query_followup_tasks",
        "manage_followup_task",
        "query_workload",
        "query_workstation_tasks",
        "query_call_logs",
        "create_call_log",
        "query_followup_timeline",
        "query_followup_statistics",
        "query_key_population",
        "upload_exam_report",
    ],
    "questionnaire": [
        "create_questionnaire",
        "list_questionnaires",
        "distribute_questionnaire",
        "get_questionnaire_results",
    ],
    "knowledge": [
        "search_knowledge_articles",
        "recommend_articles",
        "get_article_detail",
    ],
    "messaging": [
        "send_batch_message",
        "list_message_templates",
    ],
    "blacklist_mgmt": [
        "check_blacklist",
        "add_to_blacklist",
        "remove_from_blacklist",
    ],
    "patient_tag_mgmt": [
        "manage_patient_tags",
        "filter_patients_by_tag",
        "get_patient_portrait",
    ],
    "satisfaction_mgmt": [
        "create_satisfaction_survey",
        "get_survey_results",
    ],
    "performance_mgmt": [
        "query_performance_metrics",
        "generate_performance_report",
    ],
}

# 通用工具：始终加载，任何场景都可能用到
UNIVERSAL_TOOLS = [
    "search_knowledge",
    "navigate_to_page",
    "create_reminder",
]


def _get_disabled_from_db(db: Session) -> tuple[Set[str], Set[str]]:
    """从数据库查询禁用的工具组和工具，返回 (disabled_groups, disabled_tools)"""
    try:
        from ..models.agent_tool import AgentToolGroup, AgentTool
        disabled_groups = {
            g.code for g in
            db.query(AgentToolGroup.code).filter(AgentToolGroup.status == 0).all()
        }
        disabled_tools = {
            t.name for t in
            db.query(AgentTool.name).filter(AgentTool.status == 0).all()
        }
        return disabled_groups, disabled_tools
    except Exception:
        return set(), set()


def _get_role_restricted_tools(db: Session, user_role: str) -> Set[str]:
    """查询当前角色不可用的工具（工具配置了 allowed_roles 且不含当前角色）"""
    try:
        from ..models.agent_tool import AgentTool
        restricted = set()
        tools_with_roles = db.query(AgentTool.name, AgentTool.allowed_roles).filter(
            AgentTool.status == 1,
            AgentTool.allowed_roles.isnot(None),
        ).all()
        for t in tools_with_roles:
            roles = t.allowed_roles
            if isinstance(roles, list) and len(roles) > 0 and user_role not in roles:
                restricted.add(t.name)
        return restricted
    except Exception:
        return set()


def resolve_needed_tool_names(
    group_names: List[str],
    db: Optional[Session] = None,
    user_role: Optional[str] = None,
) -> Set[str]:
    """根据工具组名列表，解析出最终需要的工具名集合（含通用工具，排除禁用/角色限制）

    此方法不需要预先加载工具实例，仅做名称级别的解析，用于按需加载。
    """
    disabled_groups, disabled_tools = _get_disabled_from_db(db) if db else (set(), set())
    active_groups = [g for g in group_names if g not in disabled_groups]

    needed = set(UNIVERSAL_TOOLS)
    for g in active_groups:
        needed.update(TOOL_GROUPS.get(g, []))

    needed -= disabled_tools

    if user_role and db:
        role_restricted = _get_role_restricted_tools(db, user_role)
        needed -= role_restricted

    return needed


def get_tools_by_groups(
    all_tools: List,
    group_names: List[str],
    db: Optional[Session] = None,
    user_role: Optional[str] = None,
) -> List:
    """从全量工具中筛选指定组的工具 + 通用工具，并排除数据库中禁用的项

    参数:
    - all_tools: get_agent_tools() 返回的全量工具列表
    - group_names: IntentRouter.route() 返回的工具组名列表
    - db: 数据库会话（可选），提供时会读取禁用状态
    - user_role: 用户角色（可选），提供时会进行角色权限过滤

    返回: 筛选后的工具列表
    """
    # 查询数据库禁用状态
    disabled_groups, disabled_tools = _get_disabled_from_db(db) if db else (set(), set())

    # 过滤掉被禁用的工具组
    active_groups = [g for g in group_names if g not in disabled_groups]

    needed = set(UNIVERSAL_TOOLS)
    for g in active_groups:
        needed.update(TOOL_GROUPS.get(g, []))

    # 过滤掉被禁用的单个工具
    needed -= disabled_tools

    # 角色权限过滤
    if user_role and db:
        role_restricted = _get_role_restricted_tools(db, user_role)
        needed -= role_restricted

    return [t for t in all_tools if t.name in needed]


def get_skills_context(group_names: List[str], db: Optional[Session] = None) -> str:
    """根据激活的 Group codes 查询匹配 Skills 的 system_prompt，合并返回

    参数:
    - group_names: IntentRouter.route() 返回的工具组名列表
    - db: 数据库会话（可选）

    返回: 合并后的技能提示词字符串，无匹配时返回空字符串
    """
    if not db:
        return ""
    try:
        from ..models.agent_tool import AgentSkill

        # 查询所有启用的技能
        skills = db.query(AgentSkill).filter(AgentSkill.status == 1).all()
        if not skills:
            return ""

        matched_prompts = []
        group_set = set(group_names)

        for skill in skills:
            # 通用技能始终激活
            if skill.is_universal:
                if skill.system_prompt:
                    matched_prompts.append(f"### {skill.name}\n{skill.system_prompt}")
                continue

            # 非通用技能：检查 group_codes 是否与激活的 groups 有交集
            skill_groups = set(skill.group_codes or [])
            if skill_groups & group_set:
                if skill.system_prompt:
                    matched_prompts.append(f"### {skill.name}\n{skill.system_prompt}")

        return "\n\n".join(matched_prompts)
    except Exception as e:
        print(f"[warn] get_skills_context failed: {e}")
        return ""
