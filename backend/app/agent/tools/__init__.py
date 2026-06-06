"""Agent 工具集 - 模块化入口

所有工具按领域拆分到子模块，每个子模块导出 register(db, user_id) -> list 工厂函数。
本文件汇总所有模块，对外暴露 get_agent_tools / get_tools_by_names 接口。
"""

from typing import List, Set
from sqlalchemy.orm import Session

from .health_data import register as health_data_tools
from .medication import register as medication_tools
from .lifestyle import register as lifestyle_tools
from .profile import register as profile_tools
from .followup import register as followup_tools
from .alert import register as alert_tools
from .report_goal import register as report_goal_tools
from .navigation import register as navigation_tools
from .knowledge import register as knowledge_tools
from .system import register as system_tools
from .questionnaire import register as questionnaire_tools
from .tag import register as tag_tools
from .message import register as message_tools
from .blacklist import register as blacklist_tools
from .satisfaction import register as satisfaction_tools
from .performance import register as performance_tools
from .encounter import register as encounter_tools
from .exam_report import register as exam_report_tools

_MODULES = [
    health_data_tools,
    medication_tools,
    lifestyle_tools,
    profile_tools,
    followup_tools,
    alert_tools,
    report_goal_tools,
    navigation_tools,
    knowledge_tools,
    system_tools,
    questionnaire_tools,
    tag_tools,
    message_tools,
    blacklist_tools,
    satisfaction_tools,
    performance_tools,
    encounter_tools,
    exam_report_tools,
]

# 工具名 → register 函数 的映射（按需加载的核心）
_TOOL_MODULE_MAP = {
    # health_data
    "query_health_data": health_data_tools,
    "analyze_health_trend": health_data_tools,
    "record_health_data": health_data_tools,
    "calculate_health_metrics": health_data_tools,
    "get_dashboard_summary": health_data_tools,
    # medication
    "manage_medication": medication_tools,
    "log_medication": medication_tools,
    "check_medication_adherence": medication_tools,
    # lifestyle
    "log_diet": lifestyle_tools,
    "analyze_diet": lifestyle_tools,
    "log_exercise": lifestyle_tools,
    "analyze_exercise_impact": lifestyle_tools,
    # profile
    "get_patient_profile": profile_tools,
    "manage_patient_profile": profile_tools,
    "start_patient_enrollment": profile_tools,
    "manage_complication": profile_tools,
    "manage_device": profile_tools,
    # followup
    "manage_follow_up": followup_tools,
    "query_followup_tasks": followup_tools,
    "manage_followup_task": followup_tools,
    "query_workload": followup_tools,
    "query_workstation_tasks": followup_tools,
    "query_call_logs": followup_tools,
    "create_call_log": followup_tools,
    "query_followup_timeline": followup_tools,
    "query_followup_statistics": followup_tools,
    "query_key_population": followup_tools,
    # alert
    "check_alerts": alert_tools,
    "manage_alert_rules": alert_tools,
    "handle_alert": alert_tools,
    "generate_intervention_plan": alert_tools,
    "push_health_education": alert_tools,
    "query_health_education": alert_tools,
    "evaluate_control_rate": alert_tools,
    # report_goal
    "generate_health_report": report_goal_tools,
    "manage_health_goal": report_goal_tools,
    "evaluate_goal_progress": report_goal_tools,
    "assess_health_risk": report_goal_tools,
    # navigation (通用)
    "navigate_to_page": navigation_tools,
    "create_reminder": navigation_tools,
    # knowledge
    "search_knowledge": knowledge_tools,
    "search_knowledge_articles": knowledge_tools,
    "recommend_articles": knowledge_tools,
    "get_article_detail": knowledge_tools,
    # system
    "get_population_stats": system_tools,
    "manage_sys_users": system_tools,
    # questionnaire
    "create_questionnaire": questionnaire_tools,
    "list_questionnaires": questionnaire_tools,
    "distribute_questionnaire": questionnaire_tools,
    "get_questionnaire_results": questionnaire_tools,
    # tag
    "manage_patient_tags": tag_tools,
    "filter_patients_by_tag": tag_tools,
    "get_patient_portrait": tag_tools,
    # message
    "send_batch_message": message_tools,
    "list_message_templates": message_tools,
    # blacklist
    "check_blacklist": blacklist_tools,
    "add_to_blacklist": blacklist_tools,
    "remove_from_blacklist": blacklist_tools,
    # satisfaction
    "create_satisfaction_survey": satisfaction_tools,
    "get_survey_results": satisfaction_tools,
    # performance
    "query_performance_metrics": performance_tools,
    "generate_performance_report": performance_tools,
    # encounter
    "manage_encounter": encounter_tools,
    # exam_report
    "upload_exam_report": exam_report_tools,
}


def get_agent_tools(db: Session, user_id: int) -> List:
    """汇总所有模块的工具（全量加载，兼容旧调用方式）"""
    all_tools = []
    for register_fn in _MODULES:
        all_tools.extend(register_fn(db, user_id))
    return all_tools


def get_tools_by_names(db: Session, user_id: int, tool_names: Set[str]) -> List:
    """按需加载：只实例化包含所需工具名的模块，返回筛选后的工具列表

    相比 get_agent_tools() 全量加载 16 个模块 62 个工具，
    此方法只加载涉及的模块（通常 2-4 个），大幅减少初始化耗时。
    """
    # 找出需要调用的 register 函数（去重）
    needed_registers = set()
    for name in tool_names:
        reg = _TOOL_MODULE_MAP.get(name)
        if reg:
            needed_registers.add(reg)

    # 只调用需要的模块
    all_tools = []
    for register_fn in needed_registers:
        all_tools.extend(register_fn(db, user_id))

    # 从加载的工具中筛选出精确匹配的
    return [t for t in all_tools if t.name in tool_names]
