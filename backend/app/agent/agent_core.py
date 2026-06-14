"""AI智能体核心引擎 - 基于LangChain的Agent实现

核心改进：严格分离 operator_id 和 patient_id
- operator_id: 医生/管理师（chat_history 归属、角色适配）
- patient_id:  当前患者（工具查询/写入的数据主体）
"""

import sys
import logging
import os
import time

# Windows GBK 编码修复（防止 LangChain callback / logging 输出 emoji 崩溃）
if sys.platform == "win32":
    for _s in ("stdout", "stderr"):
        _obj = getattr(sys, _s, None)
        if _obj and hasattr(_obj, "reconfigure"):
            try:
                _obj.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

from ..core.llm import create_llm
from .tools import get_tools_by_names
from .memory import AgentMemory
from .prompts import SYSTEM_PROMPT, VOICE_MODE_SUPPLEMENT
from .intent_router import IntentRouter, HybridIntentRouter
from .tool_groups import resolve_needed_tool_names, get_skills_context

load_dotenv(override=True)

logger = logging.getLogger("agent_core")


class ChronicDiseaseAgent:
    """慢病管理AI智能体"""

    def __init__(
        self,
        db: Session,
        operator_id: int,
        patient_id: Optional[int] = None,
        session_id: str = None,
        role: str = None,
        message: str = "",
        voice_mode: bool = False,
        patient_name: Optional[str] = None,
        pending_action: Optional[str] = None,
        collected_params: Optional[dict] = None,
        # 兼容旧调用方式
        user_id: int = None,
    ):
        t0 = time.time()
        self.db = db

        # ── 兼容旧代码：如果通过 user_id= 调用，映射到 operator_id ──
        if user_id is not None and operator_id is None:
            operator_id = user_id
        if operator_id is None:
            operator_id = user_id or 0

        self.operator_id = operator_id
        self.patient_id = patient_id or operator_id  # 未指定患者时，兼容旧行为
        self.role = role

        # 初始化记忆系统（operator_id 管历史，patient_id 管上下文）
        self.memory = AgentMemory(
            db,
            operator_id=self.operator_id,
            session_id=session_id,
            patient_id=self.patient_id,
            patient_name=patient_name,
            pending_action=pending_action,
            collected_params=collected_params,
        )

        # 初始化LLM
        self.llm = create_llm(streaming=True)

        # ---- 意图路由（混合：缓存 → LLM 语义分类 → 关键字 fallback）----
        context_messages = self.memory.get_conversation_history(limit=10)
        intent = HybridIntentRouter().route(message, context_messages=context_messages, role=role)
        self._intent_result = intent  # 供审计日志使用
        groups = intent.groups

        # ---- 按需加载工具（核心优化：只加载需要的模块）----
        # 工具绑定 patient_id，确保查询/写入的是正确患者的数据
        needed_names = resolve_needed_tool_names(groups, db, user_role=role)
        self.tools = get_tools_by_names(db, self.patient_id, needed_names)
        t_tools = time.time()
        logger.info(
            "[Agent] operator=%d patient=%d 意图=%s 置信=%.2f 需要工具=%d 实际加载=%d 耗时=%.0fms",
            self.operator_id, self.patient_id,
            groups, intent.confidence, len(needed_names), len(self.tools), (t_tools - t0) * 1000,
        )

        # 根据角色构建系统提示词
        role_context = ""
        if role:
            role_descriptions = {
                "doctor": "你当前以医生身份服务。侧重临床决策、用药调整、风险评估、随访安排。",
                "nutritionist": "你当前以营养师身份服务。侧重饮食方案、营养分析、膳食搭配建议。",
                "health_manager": "你当前以健康管理师身份服务。侧重日常管理、运动指导、健康教育、设备监测。",
            }
            role_context = role_descriptions.get(role, "")

        system_prompt_with_role = SYSTEM_PROMPT + f"\n\n## 当前角色\n{role_context}" if role_context else SYSTEM_PROMPT

        # 注入技能提示词
        skill_context = get_skills_context(groups, db)
        if skill_context:
            system_prompt_with_role += f"\n\n## 技能专项指导\n{skill_context}"

        # 语音模式：追加口语化指导
        if voice_mode:
            system_prompt_with_role += VOICE_MODE_SUPPLEMENT

        # 创建Prompt模板
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt_with_role),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        # 创建Agent
        self.agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=self.prompt
        )

        # 创建Agent执行器
        # Windows 上 verbose=True 会导致 print emoji 时 GBK 编码崩溃，默认关闭
        _verbose = os.getenv("AGENT_VERBOSE", "False") == "True"
        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=_verbose,
            max_iterations=int(os.getenv("AGENT_MAX_ITERATIONS", "10")),
            handle_parsing_errors=True,
            return_intermediate_steps=True
        )

        logger.info("[Agent] 初始化完成 总耗时=%.0fms", (time.time() - t0) * 1000)

    async def chat(self, user_message: str) -> Dict[str, Any]:
        """与用户对话"""
        try:
            self.memory.add_message("user", user_message)
            chat_history = self.memory.format_for_llm()

            result = await self.agent_executor.ainvoke({
                "input": user_message,
                "chat_history": chat_history
            })

            response = result.get("output", "抱歉，我遇到了一些问题。")
            intermediate_steps = result.get("intermediate_steps", [])

            tool_calls = []
            for step in intermediate_steps:
                if len(step) >= 2:
                    action, observation = step[0], step[1]
                    tool_calls.append({
                        "tool": action.tool if hasattr(action, 'tool') else "unknown",
                        "input": action.tool_input if hasattr(action, 'tool_input') else {},
                        "output": str(observation)
                    })

            self.memory.add_message("assistant", response, tool_calls)

            return {
                "response": response,
                "tool_calls": tool_calls,
                "session_id": self.memory.session_id
            }

        except Exception as e:
            error_msg = f"处理消息时出错：{str(e)}"
            print(f"Agent Error: {error_msg}")
            return {
                "response": "抱歉，我遇到了一些技术问题。请稍后再试。",
                "error": error_msg,
                "session_id": self.memory.session_id
            }

    def get_conversation_history(self) -> List[Dict]:
        """获取对话历史"""
        return self.memory.get_conversation_history()

    def clear_conversation(self):
        """清除对话历史"""
        self.memory.clear_session()

    def get_user_context(self) -> Dict[str, Any]:
        """获取用户上下文"""
        return self.memory.get_user_context()


def create_agent(db: Session, user_id: int, session_id: str = None, role: str = None, message: str = "") -> ChronicDiseaseAgent:
    """创建Agent实例的工厂函数（兼容旧调用方式）"""
    return ChronicDiseaseAgent(db, operator_id=user_id, session_id=session_id, role=role, message=message)
