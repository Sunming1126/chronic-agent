"""快捷路径：对高置信度的简单意图跳过 LLM，直接调用工具 + 模板回复

适用场景：
- 建档：「帮张三建档」「给李四新建一个档案」
- 导航：「打开患者管理」「跳转到随访工作站」
- 查数据：「查一下张三的血糖」「看看最近的血压」

不适用：
- 多步骤意图（「查血糖然后帮我建个方案」）
- 需要 LLM 判断的模糊请求（「患者情况怎么样」）
- 复杂参数提取（「帮我安排下周三下午两点的随访」）
"""

import re
import json
import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
from sqlalchemy.orm import Session

logger = logging.getLogger("fast_path")


@dataclass
class FastPathResult:
    """快捷路径结果"""
    matched: bool = False
    response: str = ""
    tool_calls: list = None
    navigation: dict = None  # 导航事件数据（如果有）

    def __post_init__(self):
        if self.tool_calls is None:
            self.tool_calls = []


# ========== 姓名提取 ==========

# 「帮/给 + 姓名 + 建档/新建档案/...」
_ENROLLMENT_PATTERNS = [
    re.compile(r"(?:帮|给|为)(?:我)?(?:给)?[「「]?(\S{2,4}?)[」」]?(?:新建|创建|建立|建|新增|开)(?:一个)?(?:慢病)?(?:档案|建档|病历)"),
    re.compile(r"(?:帮|给|为)[「「]?(\S{2,4}?)[」」]?建档"),
    re.compile(r"(\S{2,4}?)(?:的)?(?:慢病)?建档"),
    re.compile(r"(?:新建|创建)(?:一个)?(?:慢病)?档案.*?(?:患者|姓名|叫)[「「]?(\S{2,4}?)[」」]?"),
]

# 「查/看 + 姓名 + 的 + 血糖/血压/...」 — 无姓名 pattern 优先
_QUERY_DATA_PATTERNS = [
    re.compile(r"(?:查|看|查看|查一下|看看|查询)(?:一下)?(?:最近的?)?(血糖|血压|体重|健康数据)"),
    re.compile(r"(?:查|看|查看|查一下|看看|查询)(?:一下)?([\u4e00-\u9fff]{2,3})(?:的)(?:最近的?)?(血糖|血压|体重|健康数据)"),
]

# 「打开/跳转到 + 页面名」
_NAVIGATE_PATTERNS = [
    re.compile(r"(?:打开|跳转到|进入|去|切换到|转到|打开一下|帮我打开)(.+?)(?:页面)?$"),
]

# 页面名 → page key 映射
_PAGE_NAME_MAP = {
    "患者管理": "patient.list", "患者列表": "patient.list",
    "建档": "patient.profile", "慢病建档": "patient.profile",
    "健康概览": "health.dashboard", "仪表盘": "health.dashboard",
    "健康数据": "health.data", "血糖数据": "health.data", "血压数据": "health.data",
    "健康报告": "health.report",
    "健康目标": "health.goal",
    "健康宣教": "health.edu",
    "运动管理": "health.exercise",
    "饮食指导": "health.diet",
    "预警中心": "alert.list", "预警": "alert.list",
    "效果评估": "alert.evaluation",
    "干预方案": "alert.intervention",
    "设备管理": "device.list",
    "随访记录": "followup.records",
    "随访任务": "followup.task", "任务配置": "followup.task",
    "工作量看板": "followup.workload",
    "工作台": "followup.workstation", "随访工作台": "followup.workstation", "工作站": "followup.workstation",
    "随访溯源": "followup.trace",
    "随访统计": "followup.stats",
    "云呼叫": "followup.call",
    "重点人群": "population.key",
    "监控大屏": "monitor.screen", "数据大屏": "monitor.screen",
    "统计报表": "stats.report",
    "问卷管理": "questionnaire.list",
    "知识库": "knowledge.list",
    "批量消息": "message.batch",
    "满意度调查": "satisfaction.list",
    "绩效统计": "performance.dashboard",
    "首页": "home",
    "用户管理": "system.user",
    "角色管理": "system.role",
    "黑名单": "blacklist.list",
    "标签管理": "patient.tag", "患者标签": "patient.tag",
    "智能推送": "push.smart",
    "疾病宣教库": "edu.disease",
    "自定义宣教库": "edu.custom",
    "AI对话": "chat.fullscreen", "全屏对话": "chat.fullscreen",
}


def try_fast_path(message: str, db: Session, user_id: int) -> FastPathResult:
    """尝试匹配快捷路径，匹配成功则直接执行并返回结果

    返回 FastPathResult，matched=False 表示未匹配，应走正常 Agent 流程。
    """
    msg = message.strip()

    # 过滤掉太长或包含多意图信号的消息
    if len(msg) > 50 or any(w in msg for w in ["然后", "接着", "之后", "并且", "同时", "还要"]):
        return FastPathResult(matched=False)

    # 1. 查看档案快捷路径（优先于建档，避免「看张三的档案」被建档匹配）
    result = _try_view_profile(msg, db, user_id)
    if result.matched:
        return result

    # 2. 建档快捷路径
    result = _try_enrollment(msg, db, user_id)
    if result.matched:
        return result

    # 3. 导航快捷路径
    result = _try_navigate(msg, db)
    if result.matched:
        return result

    # 4. 查数据快捷路径
    result = _try_query_data(msg, db, user_id)
    if result.matched:
        return result

    return FastPathResult(matched=False)


def _try_view_profile(msg: str, db: Session, user_id: int) -> FastPathResult:
    """查看档案快捷路径 — 「看/查XX的档案」"""
    # 必须包含「查看」意图 + 「档案」
    if "档案" not in msg:
        return FastPathResult(matched=False)
    if not any(kw in msg for kw in ["看", "查", "查看", "查一下", "看看", "查询"]):
        return FastPathResult(matched=False)
    # 排除「建档」意图
    if any(kw in msg for kw in ["建档", "新建", "创建", "建立"]):
        return FastPathResult(matched=False)

    # 提取患者姓名: 多种模式匹配
    _VIEW_PROFILE_PATTERNS = [
        # 「帮我看/查 XX 的档案」（帮我开头优先匹配）
        re.compile(r"帮我(?:查一下|查看|看看|查询|查|看)(?:一下)?([\u4e00-\u9fff]{2,4}?)(?:的)?(?:慢病)?档案"),
        # 「看/查/查看 XX 的档案(信息)」（长 alternation 放前面避免被短的吃掉）
        re.compile(r"(?:查一下|查看|看看|查询|查|看)(?:一下)?([\u4e00-\u9fff]{2,4}?)(?:的)?(?:慢病)?档案"),
    ]

    patient_name = None
    for pattern in _VIEW_PROFILE_PATTERNS:
        m = pattern.search(msg)
        if m:
            patient_name = m.group(1)
            break

    if not patient_name:
        return FastPathResult(matched=False)

    if patient_name in ("我", "他", "她", "患者", "病人", "一个", "这个", "帮我"):
        return FastPathResult(matched=False)

    from .tools._navigation_map import resolve_page, resolve_nav_suggestions
    from ..models.user import User

    patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
    if not patient:
        return FastPathResult(matched=False)  # 找不到患者，交给 LLM

    route_info = resolve_page("patient.profile")
    if not route_info:
        return FastPathResult(matched=False)

    nav_data = {
        "__navigation__": True,
        "auto_navigate": True,
        "path": route_info["path"],
        "title": route_info["title"],
        "reason": f"查看患者「{patient_name}」的档案",
        "params": {"patient_id": patient.id},
        "suggestions": resolve_nav_suggestions(route_info["path"]),
    }

    response = f"好的，正在为您打开「{patient_name}」的档案页面~"

    logger.info("[FastPath] 查看档案快捷 patient=%s id=%d", patient_name, patient.id)
    return FastPathResult(
        matched=True,
        response=response,
        tool_calls=[{"tool": "navigate_to_page", "output": json.dumps(nav_data, ensure_ascii=False)}],
        navigation=nav_data,
    )


def _try_enrollment(msg: str, db: Session, user_id: int) -> FastPathResult:
    """建档快捷路径 — 仅匹配明确的「建档」意图"""
    # 必须包含建档相关关键词（不再包含泛泛的"档案"）
    if not any(kw in msg for kw in ["建档", "建立档案", "新建档案", "创建档案"]):
        return FastPathResult(matched=False)
    # 排除查看意图：「看XX的建档信息」不走这里
    if any(kw in msg for kw in ["查看建档", "看看建档", "看建档"]):
        return FastPathResult(matched=False)

    patient_name = None
    for pattern in _ENROLLMENT_PATTERNS:
        m = pattern.search(msg)
        if m:
            patient_name = m.group(1)
            break

    # 如果没提取到姓名，也走快捷路径但不带姓名
    from .tools._navigation_map import resolve_page, resolve_nav_suggestions
    from ..models.user import User
    from ..models import PatientProfile

    prefill = {}
    status_msg = ""

    if patient_name:
        # 过滤掉明显不是姓名的词
        if patient_name in ("我", "他", "她", "患者", "病人", "一个", "这个"):
            patient_name = None

    if patient_name:
        patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
        if patient:
            prefill["patient_id"] = patient.id
            existing = db.query(PatientProfile).filter(PatientProfile.user_id == patient.id).first()
            if existing:
                completed = existing.completed_steps or []
                status_msg = f"患者「{patient_name}」已有档案（已完成 {len(completed)}/8 步），跳转后将继续完善。"
            else:
                status_msg = f"患者「{patient_name}」暂无档案，跳转后可开始新建。"
        else:
            status_msg = f"未找到患者「{patient_name}」，跳转到建档页面后可手动查找。"
    else:
        status_msg = "跳转到慢病建档页面。"

    nav_data = {
        "__navigation__": True,
        "auto_navigate": True,
        "path": "/patient-profile",
        "title": "慢病建档",
        "reason": status_msg,
        "params": prefill,
        "suggestions": resolve_nav_suggestions("/patient-profile"),
    }

    response = f"好的，{status_msg}正在为您跳转到建档页面。"

    logger.info("[FastPath] 建档快捷 patient=%s", patient_name)
    return FastPathResult(
        matched=True,
        response=response,
        tool_calls=[{"tool": "start_patient_enrollment", "output": json.dumps(nav_data, ensure_ascii=False)}],
        navigation=nav_data,
    )


def _try_navigate(msg: str, db: Session) -> FastPathResult:
    """导航快捷路径"""
    if not any(kw in msg for kw in ["打开", "跳转", "进入", "去", "切换到", "转到"]):
        return FastPathResult(matched=False)

    page_key = None
    page_title = None

    # 先尝试直接从页面名映射
    for name, key in _PAGE_NAME_MAP.items():
        if name in msg:
            page_key = key
            page_title = name
            break

    if not page_key:
        # 尝试正则提取
        for pattern in _NAVIGATE_PATTERNS:
            m = pattern.search(msg)
            if m:
                target = m.group(1).strip()
                if target in _PAGE_NAME_MAP:
                    page_key = _PAGE_NAME_MAP[target]
                    page_title = target
                break

    if not page_key:
        return FastPathResult(matched=False)

    from .tools._navigation_map import resolve_page, resolve_nav_suggestions

    route_info = resolve_page(page_key)
    if not route_info:
        return FastPathResult(matched=False)

    nav_data = {
        "__navigation__": True,
        "auto_navigate": True,
        "path": route_info["path"],
        "title": route_info["title"],
        "reason": f"为您打开{route_info['title']}",
        "params": {},
        "suggestions": resolve_nav_suggestions(route_info["path"]),
    }

    response = f"正在为您打开「{route_info['title']}」页面。"

    logger.info("[FastPath] 导航快捷 page=%s", page_key)
    return FastPathResult(
        matched=True,
        response=response,
        tool_calls=[{"tool": "navigate_to_page", "output": json.dumps(nav_data, ensure_ascii=False)}],
        navigation=nav_data,
    )


def _try_query_data(msg: str, db: Session, user_id: int) -> FastPathResult:
    """查数据快捷路径 — 导航到健康数据页 + 对应 tab"""
    if not any(kw in msg for kw in ["查", "看", "查看", "查询", "看看"]):
        return FastPathResult(matched=False)

    patient_name = None
    data_type = None

    for pattern in _QUERY_DATA_PATTERNS:
        m = pattern.search(msg)
        if m:
            groups = m.groups()
            if len(groups) == 2:
                patient_name, data_type = groups
            elif len(groups) == 1:
                data_type = groups[0]
            break

    if not data_type:
        return FastPathResult(matched=False)

    # 数据类型 → tab 映射
    tab_map = {"血糖": "glucose", "血压": "pressure", "体重": "weight", "健康数据": None}
    tab = tab_map.get(data_type)

    from .tools._navigation_map import resolve_page, resolve_nav_suggestions
    from ..models.user import User

    params: Dict[str, Any] = {}
    if tab:
        params["tab"] = tab

    name_msg = ""
    if patient_name and patient_name not in ("我", "他", "她", "患者", "病人"):
        patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
        if patient:
            params["patient_id"] = patient.id
            name_msg = f"「{patient_name}」的"
        else:
            return FastPathResult(matched=False)  # 找不到患者，交给 LLM 处理

    route_info = resolve_page("health.data")
    nav_data = {
        "__navigation__": True,
        "auto_navigate": True,
        "path": route_info["path"],
        "title": route_info["title"],
        "reason": f"查看{name_msg}{data_type}数据",
        "params": params,
        "suggestions": resolve_nav_suggestions(route_info["path"]),
    }

    response = f"正在为您打开{name_msg}{data_type}数据页面。"

    logger.info("[FastPath] 查数据快捷 patient=%s type=%s", patient_name, data_type)
    return FastPathResult(
        matched=True,
        response=response,
        tool_calls=[{"tool": "navigate_to_page", "output": json.dumps(nav_data, ensure_ascii=False)}],
        navigation=nav_data,
    )
