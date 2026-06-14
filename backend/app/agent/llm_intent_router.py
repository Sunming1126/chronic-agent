"""基于 LLM 的意图路由器 — 替代关键字匹配，实现语义理解

关键设计：
1. 使用轻量快速模型（glm-4-flash），降低延迟和成本
2. temperature=0 保证确定性输出
3. 结构化 JSON 输出，含 needs_clarification 字段
4. 出错时返回 None，由调用方 fallback 到关键字路由
"""

import json
import logging
import os
import time
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.llm import create_llm

logger = logging.getLogger("llm_intent_router")

# ── 意图分类 System Prompt ──
INTENT_SYSTEM_PROMPT = """你是慢病管理系统的意图分类器。根据用户输入，判断应该激活哪个工具组。

## 可用工具组
- health_data: 血糖、血压、体重、BMI、健康数据查询/录入/趋势分析
- medication: 药物管理、服药记录、打卡、依从性、处方
- lifestyle: 饮食记录/分析、运动记录/分析、热量
- profile_followup: 患者建档、随访计划/记录、并发症、病史、过敏、设备、就诊/门诊/住院
- alert_intervention: 预警、干预方案、健康宣教、报告生成、健康目标、效果评估、风险、控制率
- exam_followup: 随访任务配置、工作量、工作站、通话/呼叫追踪、重点人群、体检报告上传/解读
- system: 人群统计、用户/角色/菜单管理
- questionnaire: 问卷/调查表创建、分发、结果分析
- knowledge: 知识库搜索、文章推荐、科普
- messaging: 批量消息、短信、群发、模板
- blacklist_mgmt: 黑名单检查、添加、移除
- patient_tag_mgmt: 患者标签、画像、分类筛选
- satisfaction_mgmt: 满意度调查、评价反馈
- performance_mgmt: 绩效统计、排名、考核

## 规则
1. 深入理解用户真实意图，返回1-3个最匹配的工具组
2. 用户模糊时（如单发"嗯"、"好"、"是的"），参考对话历史判断意图；仍无法判断则 needs_clarification=true
3. confidence: 0.95=非常确定, 0.7=基本确定, 0.5=猜测, <0.5=不确定
4. 简短回复（≤6字）且无明确意图词时，confidence≤0.6 或 needs_clarification=true

## 输出格式
严格输出JSON，不要markdown包裹，不要额外文字：
{"groups":["health_data","medication"],"confidence":0.9,"needs_clarification":false}"""


def _create_intent_llm():
    """创建意图分类专用 LLM —— 快速模型 + 确定性输出"""
    provider = os.getenv("LLM_PROVIDER", "zhipu")
    intent_model = os.getenv("ZHIPU_INTENT_MODEL", "glm-4-flash")
    return create_llm(streaming=False, temperature=0, model=intent_model)


class LLMIntentRouter:
    """基于 LLM 的意图分类器"""

    def __init__(self):
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            self._llm = _create_intent_llm()
        return self._llm

    def classify(self, message: str, context_messages: list = None) -> Optional[dict]:
        """调用 LLM 进行意图分类

        参数:
        - message: 当前用户消息
        - context_messages: 最近对话历史 [{"role": "user"/"assistant", "content": "..."}]

        返回: {"groups": [...], "confidence": 0.9, "needs_clarification": false}
              失败时返回 None
        """
        msgs = [SystemMessage(content=INTENT_SYSTEM_PROMPT)]

        # 添加上下文（最近6轮）
        if context_messages:
            history_lines = []
            for m in context_messages[-6:]:
                role_label = "用户" if m.get("role") == "user" else "系统"
                content = m.get("content", "")[:200]  # 截断过长内容
                history_lines.append(f"{role_label}: {content}")
            if history_lines:
                context_text = "\n".join(history_lines)
                msgs.append(HumanMessage(
                    content=f"## 对话历史\n{context_text}\n\n## 当前用户输入\n{message}\n\n请输出意图分类JSON:"
                ))
                t0 = time.time()
                result = self._invoke(msgs, t0)
                return result

        # 无上下文
        msgs.append(HumanMessage(content=f"{message}\n\n请输出意图分类JSON:"))
        t0 = time.time()
        return self._invoke(msgs, t0)

    def _invoke(self, messages: list, t0: float) -> Optional[dict]:
        """调用 LLM 并解析结果"""
        try:
            response = self.llm.invoke(messages)
            content = response.content.strip()

            # 提取 JSON
            json_str = content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()

            result = json.loads(json_str)

            # 校验字段
            groups = result.get("groups", [])
            if not isinstance(groups, list) or len(groups) == 0:
                logger.warning("[LLM Intent] empty groups in response")
                return None

            elapsed = (time.time() - t0) * 1000
            logger.info(
                "[LLM Intent] classified groups=%s conf=%.2f clarify=%s (%.0fms)",
                groups, result.get("confidence", 0),
                result.get("needs_clarification", False), elapsed,
            )
            return result

        except json.JSONDecodeError as e:
            logger.warning("[LLM Intent] JSON parse error: %s, raw=%s", e, content[:200])
            return None
        except Exception as e:
            logger.warning("[LLM Intent] classification failed: %s", e)
            return None
