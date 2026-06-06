"""AI智能体记忆系统

核心改进：严格分离 operator_id（操作者/医生）和 patient_id（当前患者）
- operator_id: 用于 chat_history 归属（谁在聊天）
- patient_id:  用于患者上下文注入（在聊谁的事）
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
import uuid

from ..models import ChatHistory, User


class AgentMemory:
    """Agent记忆管理"""

    def __init__(
        self,
        db: Session,
        operator_id: int,
        session_id: str = None,
        patient_id: Optional[int] = None,
        patient_name: Optional[str] = None,
        pending_action: Optional[str] = None,
        collected_params: Optional[Dict[str, Any]] = None,
    ):
        self.db = db
        self.operator_id = operator_id
        self.patient_id = patient_id
        self.patient_name = patient_name
        self.session_id = session_id or str(uuid.uuid4())
        self.short_term_memory = []  # 当前会话的短期记忆
        self.pending_action = pending_action
        self.collected_params = collected_params

        # 兼容旧代码：部分地方可能还通过 .user_id 访问
        self.user_id = patient_id or operator_id

    def add_message(self, role: str, content: str, tool_calls: List[Dict] = None):
        """添加消息到记忆"""
        # 保存到短期记忆
        self.short_term_memory.append({
            "role": role,
            "content": content,
            "tool_calls": tool_calls
        })

        # 持久化到数据库（user_id 存 operator_id，表示这条消息是谁发的/谁收的）
        chat_record = ChatHistory(
            user_id=self.operator_id,
            session_id=self.session_id,
            role=role,
            content=content,
            tool_calls=tool_calls
        )
        self.db.add(chat_record)
        self.db.commit()

    def get_conversation_history(self, limit: int = 10) -> List[Dict]:
        """获取对话历史"""
        # 优先从短期记忆获取
        if self.short_term_memory:
            return self.short_term_memory[-limit:]

        # 从数据库加载 — 按 session_id 查（session_id 全局唯一）
        records = self.db.query(ChatHistory).filter(
            ChatHistory.session_id == self.session_id
        ).order_by(ChatHistory.created_at.desc()).limit(limit).all()

        history = []
        for record in reversed(records):
            history.append({
                "role": record.role,
                "content": record.content,
                "tool_calls": record.tool_calls
            })

        return history

    def _get_patient_context(self) -> Optional[Dict[str, Any]]:
        """获取患者上下文信息（使用 patient_id 查询）"""
        if not self.patient_id:
            return None

        user = self.db.query(User).filter(User.id == self.patient_id).first()
        if not user:
            return None

        return {
            "id": user.id,
            "name": user.name,
            "age": user.age,
            "gender": user.gender,
            "disease_type": user.disease_type.value if user.disease_type else None,
            "diagnosis_date": user.diagnosis_date.strftime("%Y-%m-%d") if user.diagnosis_date else None,
            "phone": user.phone,
        }

    def get_user_context(self) -> Dict[str, Any]:
        """获取用户上下文信息（兼容旧接口）"""
        ctx = self._get_patient_context()
        return ctx or {}

    def clear_session(self):
        """清除当前会话"""
        self.short_term_memory = []
        self.session_id = str(uuid.uuid4())

    def format_for_llm(self) -> List[Dict[str, str]]:
        """格式化为LLM可用的消息格式"""
        messages = []

        # ── 注入患者上下文（更强的结构化信息）──
        patient_ctx = self._get_patient_context()
        if patient_ctx:
            lines = [
                f"## 当前操作的患者",
                f"- 姓名：{patient_ctx['name']}",
                f"- 患者ID：{patient_ctx['id']}",
            ]
            if patient_ctx.get('age'):
                lines.append(f"- 年龄：{patient_ctx['age']}岁")
            if patient_ctx.get('gender'):
                gender_map = {'male': '男', 'female': '女'}
                lines.append(f"- 性别：{gender_map.get(patient_ctx['gender'], patient_ctx['gender'])}")
            if patient_ctx.get('disease_type'):
                disease_map = {
                    'diabetes': '糖尿病',
                    'hypertension': '高血压',
                    'both': '糖尿病和高血压',
                }
                lines.append(f"- 疾病：{disease_map.get(patient_ctx['disease_type'], patient_ctx['disease_type'])}")
            if patient_ctx.get('phone'):
                lines.append(f"- 手机号：{patient_ctx['phone']}")

            lines.append("")
            lines.append("**重要**：当用户未指定其他患者时，所有健康数据查询/录入/用药/随访等操作默认针对上述患者。")
            lines.append("当用户提到其他患者姓名时，以用户明确指定的患者为准。")

            messages.append({
                "role": "system",
                "content": "\n".join(lines)
            })
        else:
            messages.append({
                "role": "system",
                "content": "当前未选中任何患者。用户对话中提到患者姓名时，工具会自动查找。如需操作特定患者的数据，请先确认患者身份。"
            })

        # ── 注入多轮表单已收集的参数（防止LLM跨轮丢失参数）──
        if self.pending_action and self.collected_params:
            param_lines = [f"## 多轮对话已收集的参数（工具: {self.pending_action}）"]
            param_lines.append("上一轮用户已提供以下参数，请在调用工具时**务必带上这些已收集的值**，不要遗漏：")
            for k, v in self.collected_params.items():
                param_lines.append(f"- {k}: {v}")
            param_lines.append("")
            param_lines.append("用户本轮补充的新参数应与上述已收集参数合并后一起传给工具。")
            messages.append({
                "role": "system",
                "content": "\n".join(param_lines)
            })

        # ── 添加对话历史（包含工具调用摘要）──
        for msg in self.get_conversation_history():
            content = msg["content"]
            if msg.get("tool_calls") and msg["role"] == "assistant":
                tool_summary_parts = []
                for tc in msg["tool_calls"]:
                    tool_name = tc.get("tool", "unknown")
                    output = tc.get("output", "")
                    output_brief = output[:500] if isinstance(output, str) else str(output)[:500]
                    tool_summary_parts.append(f"[调用了{tool_name}: {output_brief}]")
                if tool_summary_parts:
                    content = "\n".join(tool_summary_parts) + "\n" + content
            messages.append({
                "role": msg["role"],
                "content": content
            })

        return messages
