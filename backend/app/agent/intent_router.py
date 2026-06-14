"""基于关键词的意图路由器，根据用户消息选择需要加载的工具组

增强功能：否定词过滤、多意图支持、置信度评分、兜底策略
"""

import re
from typing import List, Optional
from dataclasses import dataclass, field


@dataclass
class IntentResult:
    """意图路由结果"""
    groups: List[str]
    confidence: float = 0.0  # 0.0-1.0
    fallback: bool = False   # 是否为兜底结果


class IntentRouter:
    """基于关键词的意图路由器"""

    # 否定词列表：否定词 + 关键词 = 不匹配该组
    NEGATION_WORDS = ["不想", "不要", "别", "不用", "取消", "不需要", "不看", "不查", "不管"]

    # 否定词检测窗口（否定词和关键词之间最多间隔的字数）
    NEGATION_WINDOW = 6

    INTENT_KEYWORDS = {
        "health_data": [
            "血糖", "血压", "体重", "数据", "测量", "记录血", "录入",
            "BMI", "糖化", "仪表盘", "概览",
        ],
        "medication": [
            "药", "用药", "服药", "吃药", "打卡", "依从性", "停药", "处方",
        ],
        "lifestyle": [
            "饮食", "吃了", "早餐", "午餐", "晚餐", "运动", "快走",
            "跑步", "游泳", "锻炼", "热量", "卡路里",
        ],
        "profile_followup": [
            "建档", "档案", "创建档案", "建立档案", "新建档案", "身份证",
            "随访计划", "随访安排", "回访", "并发症", "病史", "家族史", "过敏",
            "设备", "绑定",
            "就诊", "门诊", "住院", "入院", "出院", "接诊", "挂号",
        ],
        "alert_intervention": [
            "预警", "报警", "异常", "干预", "方案", "教育", "宣教",
            "报告", "周报", "月报", "目标", "达标", "评估", "风险", "控制率",
        ],
        "system": [
            "统计", "人数", "团队", "用户管理", "成员",
        ],
        "exam_followup": [
            "随访任务", "任务配置", "工作站", "工作量", "看板", "通话", "呼叫",
            "追踪", "轨迹", "重点人群", "高风险", "人群分类",
            "随访统计", "随访记录", "完成率", "待办",
            "体检", "体检报告", "报告解读", "上传报告", "体检解读", "导入体检",
        ],
        # 新增 7 组
        "questionnaire": [
            "问卷", "调查表", "量表", "评估表", "问卷调查",
        ],
        "knowledge": [
            "知识", "文章", "科普", "推荐阅读", "知识库",
        ],
        "messaging": [
            "消息", "通知", "短信", "群发", "批量", "模板",
        ],
        "blacklist_mgmt": [
            "黑名单", "屏蔽", "拉黑",
        ],
        "patient_tag_mgmt": [
            "标签", "分类", "画像", "患者画像",
        ],
        "satisfaction_mgmt": [
            "满意度", "评价", "反馈", "满意度调查",
        ],
        "performance_mgmt": [
            "绩效", "考核", "业绩", "排名", "绩效统计",
        ],
    }

    # 兜底：不匹配任何组时的通用组（比硬编码 health_data 更合理）
    FALLBACK_GROUPS = ["health_data"]

    # 上下文延续关键词：当消息本身无法识别意图时，这些模式暗示用户在回答上轮提问
    CONTEXT_CONTINUATION_PATTERNS = [
        r"^\d{17}[\dXx]$",          # 身份证号
        r"^\d{11}$",                 # 手机号
        r"^\d{4}-\d{2}-\d{2}$",     # 日期 YYYY-MM-DD
        r"^(糖尿病|高血压|冠心病|脑卒中|慢阻肺|慢性肾病)$",  # 单独的病种名
        r"^(1型|2型|type1|type2)$",  # 糖尿病分型
        r"^(是|好|对|嗯|行|可以|没问题|好的)$",  # 确认性回复
    ]

    def _is_negated(self, message: str, keyword: str) -> bool:
        """检查关键词是否被否定词修饰"""
        kw_pos = message.find(keyword)
        if kw_pos < 0:
            return False

        # 在关键词前面的 NEGATION_WINDOW 个字符范围内查找否定词
        window_start = max(0, kw_pos - self.NEGATION_WINDOW)
        prefix = message[window_start:kw_pos]
        return any(neg in prefix for neg in self.NEGATION_WORDS)

    def _is_context_continuation(self, message: str) -> bool:
        """检查消息是否像是对上轮提问的回答（短回复、身份证号、日期等）"""
        msg = message.strip()
        # 检查预定义模式
        for pattern in self.CONTEXT_CONTINUATION_PATTERNS:
            if re.match(pattern, msg, re.IGNORECASE):
                return True
        # 非常短的回复（<=20字且无明确意图关键词）可能是上下文延续
        if len(msg) <= 20:
            has_any_keyword = any(
                kw in msg
                for keywords in self.INTENT_KEYWORDS.values()
                for kw in keywords
            )
            if not has_any_keyword:
                return True
        return False

    def route(self, message: str, context_messages: list = None) -> IntentResult:
        """根据用户消息中的关键词，返回匹配的工具组及置信度

        增强逻辑：
        1. 否定词过滤：检测否定模式（"不想看血糖"→不匹配 health_data）
        2. 多意图支持（"查血糖然后建档" → [health_data, profile_followup]）
        3. 置信度评分（匹配关键词数 / 总检测关键词数）
        4. 兜底策略：无匹配时返回通用工具组
        5. 上下文延续：当消息本身无意图但属于上轮对话的回答时，从历史消息中继承意图

        参数:
        - message: 当前用户消息
        - context_messages: 最近的对话历史 [{"role": "user"/"assistant", "content": "..."}]
        """
        matched = {}  # group -> matched_keyword_count
        total_keywords_checked = 0

        for group, keywords in self.INTENT_KEYWORDS.items():
            group_match_count = 0
            for kw in keywords:
                total_keywords_checked += 1
                if kw in message:
                    # 否定词过滤
                    if not self._is_negated(message, kw):
                        group_match_count += 1
            if group_match_count > 0:
                matched[group] = group_match_count

        if not matched:
            # 尝试上下文延续：从最近的用户消息中提取意图
            if context_messages and self._is_context_continuation(message):
                inherited = self._inherit_from_context(context_messages)
                if inherited:
                    return IntentResult(
                        groups=inherited,
                        confidence=0.5,
                        fallback=False,
                    )

            return IntentResult(
                groups=self.FALLBACK_GROUPS,
                confidence=0.0,
                fallback=True,
            )

        # 按匹配数降序排列
        sorted_groups = sorted(matched.keys(), key=lambda g: matched[g], reverse=True)

        # 置信度 = 匹配的关键词总数 / 消息长度的一个归一化指标
        total_matched = sum(matched.values())
        confidence = min(1.0, total_matched / max(len(message) / 4, 1))

        return IntentResult(
            groups=sorted_groups,
            confidence=round(confidence, 2),
            fallback=False,
        )

    def _inherit_from_context(self, context_messages: list) -> list:
        """从最近的用户消息中继承意图组（倒序扫描最近5条用户消息）"""
        user_msgs = [m["content"] for m in context_messages if m.get("role") == "user"]
        # 取最近5条（不含当前消息，因为当前消息已经在调用者侧）
        recent = user_msgs[-5:]
        for msg in reversed(recent):
            matched = {}
            for group, keywords in self.INTENT_KEYWORDS.items():
                for kw in keywords:
                    if kw in msg:
                        matched[group] = matched.get(group, 0) + 1
            if matched:
                return sorted(matched.keys(), key=lambda g: matched[g], reverse=True)
        return []


# ═══════════════════════════════════════════════════════════
#  混合意图路由器：缓存 → LLM 分类 → 关键字 fallback
# ═══════════════════════════════════════════════════════════

import logging
import os

logger = logging.getLogger("hybrid_intent_router")


class HybridIntentRouter:
    """混合意图路由器

    三级 fallback 策略：
    1. 缓存命中 → 直接返回（<1ms）
    2. 缓存未命中 → LLM 语义分类（~300-800ms）
    3. LLM 失败/不可用 → 关键字匹配（<1ms，确定性兜底）

    可通过环境变量 INTENT_ROUTER=keyword 强制只用关键字路由。
    """

    # 合法的工具组名集合（用于校验 LLM 输出）
    VALID_GROUPS = set(IntentRouter.INTENT_KEYWORDS.keys())

    def __init__(self):
        self._keyword_router: Optional[IntentRouter] = None
        self._llm_router = None
        self._cache = None
        self._mode: Optional[str] = None  # "llm" | "keyword"

    @property
    def keyword_router(self) -> IntentRouter:
        if self._keyword_router is None:
            self._keyword_router = IntentRouter()
        return self._keyword_router

    @property
    def cache(self):
        if self._cache is None:
            from .intent_cache import get_intent_cache
            self._cache = get_intent_cache()
        return self._cache

    @property
    def mode(self) -> str:
        """返回当前路由模式"""
        if self._mode is None:
            forced = os.getenv("INTENT_ROUTER", "llm").lower()
            if forced in ("llm", "keyword"):
                self._mode = forced
            else:
                self._mode = "llm"
        return self._mode

    def route(self, message: str, context_messages: list = None, role: str = None) -> IntentResult:
        """混合路由入口

        参数:
        - message: 当前用户消息
        - context_messages: 对话历史
        - role: 用户角色（用于缓存 key 区分）
        """
        # 1. 强制关键字模式
        if self.mode == "keyword":
            logger.debug("[Hybrid] keyword-only mode")
            return self.keyword_router.route(message, context_messages=context_messages)

        # 2. 缓存查询
        cached = self.cache.get(message, role or "")
        if cached:
            logger.info("[Hybrid] CACHE HIT → groups=%s", cached["groups"])
            return IntentResult(
                groups=cached["groups"],
                confidence=cached.get("confidence", 0.8),
                fallback=cached.get("fallback", False),
            )

        # 3. LLM 分类
        llm_result = self._llm_classify(message, context_messages)
        if llm_result:
            # 缓存结果
            self.cache.set(
                message, role or "",
                llm_result.groups, llm_result.confidence, llm_result.fallback,
            )
            return llm_result

        # 4. Fallback: 关键字匹配
        logger.info("[Hybrid] LLM failed, fallback to keyword router")
        kw_result = self.keyword_router.route(message, context_messages=context_messages)
        # 关键字结果也缓存（TTL 较短，避免长期掩盖 LLM 失败）
        self.cache.set(message, role or "", kw_result.groups, kw_result.confidence, kw_result.fallback)
        return kw_result

    def _llm_classify(self, message: str, context_messages: list = None) -> Optional[IntentResult]:
        """调用 LLM 意图分类，返回 IntentResult 或 None"""
        try:
            from .llm_intent_router import LLMIntentRouter

            if self._llm_router is None:
                self._llm_router = LLMIntentRouter()

            result = self._llm_router.classify(message, context_messages)
            if not result:
                return None

            groups = result.get("groups", [])
            # 过滤掉 LLM 幻觉产生的非法组名
            groups = [g for g in groups if g in self.VALID_GROUPS]

            if not groups:
                logger.warning("[Hybrid] LLM returned no valid groups, fallback")
                return None

            # needs_clarification → 降低置信度，但仍返回最佳猜测
            confidence = result.get("confidence", 0.5)
            if result.get("needs_clarification"):
                confidence = min(confidence, 0.3)

            return IntentResult(
                groups=groups,
                confidence=round(confidence, 2),
                fallback=False,
            )
        except Exception as e:
            logger.warning("[Hybrid] LLM classify error: %s", e)
            return None

    def stats(self) -> dict:
        """返回缓存和路由统计信息"""
        return {
            "mode": self.mode,
            "cache": self.cache.stats() if self._cache else {"size": 0},
        }
