"""系统Agent调用器 - 后台任务专用，独立于交互式 ChronicDiseaseAgent"""

import os
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from langchain.schema import HumanMessage, SystemMessage

from ..core.llm import create_llm
from ..database.base import SessionLocal
from .prompts import SYSTEM_REVIEW_PROMPTS

load_dotenv()


class SystemAgentInvoker:
    """系统触发的 Agent 审查器
    与用户聊天用的 ChronicDiseaseAgent 分离：
    - 不走 IntentRouter / tool_groups
    - 不走 Agent tool calling 循环
    - 直接 LLM 单次调用（更快更便宜）
    - 独立创建 DB session
    """

    def __init__(self):
        self.llm = create_llm()

    async def review_patient(self, user_id: int, trigger: str,
                              context: dict) -> Dict[str, Any]:
        """系统触发的患者审查

        Args:
            user_id: 患者ID
            trigger: 触发类型 (daily_summary / overdue_follow_up / alert_escalation / intervention_review)
            context: 触发上下文数据

        Returns:
            {summary, risk_level, suggestions, needs_human_review}
        """
        db = SessionLocal()
        try:
            # 收集患者数据作为上下文
            patient_context = self._gather_patient_context(db, user_id)

            # 获取对应的 prompt 模板
            prompt_template = SYSTEM_REVIEW_PROMPTS.get(trigger, SYSTEM_REVIEW_PROMPTS["daily_summary"])

            # 构造消息
            system_msg = SystemMessage(content=prompt_template["system"])
            human_msg = HumanMessage(content=prompt_template["human"].format(
                patient_context=patient_context,
                trigger_context=self._format_context(context),
            ))

            # 单次 LLM 调用
            response = await self.llm.ainvoke([system_msg, human_msg])
            result_text = response.content

            # 解析结果
            return self._parse_review_result(result_text, trigger)

        except Exception as e:
            print(f"[SystemAgent] review error: {e}")
            return {
                "summary": f"系统审查异常: {str(e)}",
                "risk_level": "normal",
                "suggestions": [],
                "needs_human_review": True,
            }
        finally:
            db.close()

    def _gather_patient_context(self, db: Session, user_id: int) -> str:
        """收集患者近期数据作为 LLM 上下文"""
        from ..models import User, BloodGlucose, BloodPressure
        from ..models.alert import Alert
        from ..models.follow_up import FollowUpPlan
        from ..models.medication import Medication
        from datetime import datetime, timedelta

        parts = []

        # 用户基本信息
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            disease_map = {"diabetes": "糖尿病", "hypertension": "高血压", "both": "糖尿病+高血压"}
            dt = disease_map.get(str(user.disease_type.value), "未知") if user.disease_type else "未知"
            parts.append(f"患者: {user.name or user.username}, 年龄: {user.age or '未知'}, 疾病类型: {dt}")

        # 近7天血糖
        week_ago = datetime.now() - timedelta(days=7)
        glucoses = db.query(BloodGlucose).filter(
            BloodGlucose.user_id == user_id,
            BloodGlucose.measured_at >= week_ago,
        ).order_by(BloodGlucose.measured_at.desc()).limit(10).all()
        if glucoses:
            values = [f"{g.value}({g.measured_at.strftime('%m-%d')})" for g in glucoses]
            parts.append(f"近期血糖: {', '.join(values)}")

        # 近7天血压
        pressures = db.query(BloodPressure).filter(
            BloodPressure.user_id == user_id,
            BloodPressure.measured_at >= week_ago,
        ).order_by(BloodPressure.measured_at.desc()).limit(10).all()
        if pressures:
            values = [f"{p.systolic}/{p.diastolic}({p.measured_at.strftime('%m-%d')})" for p in pressures]
            parts.append(f"近期血压: {', '.join(values)}")

        # 未处理预警
        unhandled = db.query(Alert).filter(
            Alert.user_id == user_id,
            Alert.is_handled == False,
        ).order_by(Alert.created_at.desc()).limit(5).all()
        if unhandled:
            alerts_text = [f"{a.title}({a.severity})" for a in unhandled]
            parts.append(f"未处理预警: {', '.join(alerts_text)}")

        # 当前用药
        meds = db.query(Medication).filter(
            Medication.user_id == user_id,
            Medication.is_active == True,
        ).all()
        if meds:
            med_text = [f"{m.name} {m.dosage}" for m in meds]
            parts.append(f"当前用药: {', '.join(med_text)}")

        # 随访计划
        plans = db.query(FollowUpPlan).filter(
            FollowUpPlan.user_id == user_id,
            FollowUpPlan.status == "active",
        ).all()
        if plans:
            plan_text = [f"{p.plan_name}(下次:{p.next_follow_date})" for p in plans]
            parts.append(f"随访计划: {', '.join(plan_text)}")

        return "\n".join(parts) if parts else "暂无患者数据"

    def _format_context(self, context: dict) -> str:
        """格式化触发上下文"""
        # 过滤内部字段
        clean = {k: v for k, v in context.items() if not k.startswith("_")}
        return "\n".join(f"- {k}: {v}" for k, v in clean.items())

    def _parse_review_result(self, text: str, trigger: str) -> Dict[str, Any]:
        """解析 LLM 输出为结构化结果"""
        # 简单解析策略：提取关键信息
        risk_level = "normal"
        if any(w in text for w in ["危急", "严重", "紧急", "立即"]):
            risk_level = "critical"
        elif any(w in text for w in ["偏高", "异常", "注意", "风险"]):
            risk_level = "high"
        elif any(w in text for w in ["关注", "建议"]):
            risk_level = "normal"

        # 提取建议（寻找数字编号的行）
        suggestions = []
        for line in text.split("\n"):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith("-") or line.startswith("•")):
                suggestions.append(line.lstrip("0123456789.-•） "))

        needs_human = risk_level in ("critical", "high")

        return {
            "summary": text[:200],
            "risk_level": risk_level,
            "suggestions": suggestions[:5],
            "needs_human_review": needs_human,
        }
