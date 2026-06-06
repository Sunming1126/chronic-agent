"""动态随访路径执行引擎"""

import logging
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class FollowUpPathEngine:
    """路径执行引擎 — 条件评估、节点跳转"""

    def evaluate_node(self, db: Session, patient_id: int,
                      node: Any, context: Dict[str, Any]) -> Dict[str, Any]:
        """评估当前节点，返回执行结果和下一节点

        Args:
            db: 数据库会话
            patient_id: 患者ID
            node: FollowUpPathNode 实例
            context: 上下文数据（健康数据、问卷结果等）

        Returns:
            {action: str, next_node_id: int|None, data: dict}
        """
        handler = {
            "start": self._handle_start,
            "follow_up": self._handle_follow_up,
            "questionnaire": self._handle_questionnaire,
            "condition": self._handle_condition,
            "action": self._handle_action,
            "end": self._handle_end,
        }.get(node.node_type)

        if not handler:
            logger.warning("未知节点类型: %s", node.node_type)
            return {"action": "error", "next_node_id": None, "data": {"error": f"未知节点类型: {node.node_type}"}}

        result = handler(db, patient_id, node, context)
        logger.info("节点执行: patient=%d, node=%d(%s), action=%s",
                     patient_id, node.id, node.node_type, result["action"])
        return result

    def advance_patient(self, db: Session, patient_id: int,
                        plan_id: int, context: Dict[str, Any]) -> Dict[str, Any]:
        """推进患者到路径的下一个节点"""
        from ..models.follow_up import FollowUpPlan
        from ..models.followup_path import FollowUpPathNode

        plan = db.query(FollowUpPlan).filter(FollowUpPlan.id == plan_id).first()
        if not plan or not plan.path_id or not plan.current_node_id:
            return {"action": "no_path", "message": "该计划未关联路径"}

        current_node = db.query(FollowUpPathNode).filter(
            FollowUpPathNode.id == plan.current_node_id
        ).first()
        if not current_node:
            return {"action": "error", "message": "当前节点不存在"}

        result = self.evaluate_node(db, patient_id, current_node, context)

        # 如果有下一节点，更新计划
        next_node_id = result.get("next_node_id")
        if next_node_id:
            plan.current_node_id = next_node_id
            db.commit()

        return result

    def _handle_start(self, db: Session, patient_id: int,
                      node: Any, context: dict) -> dict:
        """起始节点 — 直接跳转到第一个下一节点"""
        next_id = self._get_first_next(node)
        return {"action": "proceed", "next_node_id": next_id, "data": {}}

    def _handle_follow_up(self, db: Session, patient_id: int,
                          node: Any, context: dict) -> dict:
        """随访节点 — 创建随访任务"""
        config = node.config or {}
        return {
            "action": "create_followup",
            "next_node_id": self._get_first_next(node),
            "data": {
                "followup_type": config.get("followup_type", "regular"),
                "template_id": config.get("template_id"),
                "days_after": config.get("days_after", 30),
            }
        }

    def _handle_questionnaire(self, db: Session, patient_id: int,
                              node: Any, context: dict) -> dict:
        """问卷节点 — 分发问卷"""
        config = node.config or {}
        return {
            "action": "distribute_questionnaire",
            "next_node_id": self._get_first_next(node),
            "data": {
                "questionnaire_id": config.get("questionnaire_id"),
            }
        }

    def _handle_condition(self, db: Session, patient_id: int,
                          node: Any, context: dict) -> dict:
        """条件节点 — 评估条件表达式并选择分支"""
        config = node.config or {}
        next_nodes = node.next_nodes or []

        # 简易条件评估
        condition_field = config.get("field", "")
        condition_op = config.get("operator", "==")
        condition_value = config.get("value")

        actual_value = context.get(condition_field)
        matched = self._evaluate_condition(actual_value, condition_op, condition_value)

        # 选择分支：matched → 第一个 next_node，否则 → 第二个（fallback）
        if matched and len(next_nodes) > 0:
            next_id = next_nodes[0].get("node_id") if isinstance(next_nodes[0], dict) else next_nodes[0]
        elif len(next_nodes) > 1:
            next_id = next_nodes[1].get("node_id") if isinstance(next_nodes[1], dict) else next_nodes[1]
        else:
            next_id = None

        return {
            "action": "condition_evaluated",
            "next_node_id": next_id,
            "data": {"field": condition_field, "matched": matched}
        }

    def _handle_action(self, db: Session, patient_id: int,
                       node: Any, context: dict) -> dict:
        """动作节点 — 执行自定义动作"""
        config = node.config or {}
        action_type = config.get("action_type", "notify")
        return {
            "action": f"execute_{action_type}",
            "next_node_id": self._get_first_next(node),
            "data": config,
        }

    def _handle_end(self, db: Session, patient_id: int,
                    node: Any, context: dict) -> dict:
        """结束节点"""
        return {"action": "path_completed", "next_node_id": None, "data": {}}

    def _get_first_next(self, node: Any) -> Optional[int]:
        """获取第一个下一节点 ID"""
        next_nodes = node.next_nodes or []
        if not next_nodes:
            return None
        first = next_nodes[0]
        return first.get("node_id") if isinstance(first, dict) else first

    def _evaluate_condition(self, actual: Any, operator: str, expected: Any) -> bool:
        """评估简单条件表达式"""
        try:
            if actual is None:
                return False
            if operator == "==":
                return str(actual) == str(expected)
            if operator == "!=":
                return str(actual) != str(expected)
            if operator == ">":
                return float(actual) > float(expected)
            if operator == ">=":
                return float(actual) >= float(expected)
            if operator == "<":
                return float(actual) < float(expected)
            if operator == "<=":
                return float(actual) <= float(expected)
            if operator == "in":
                return str(actual) in (expected if isinstance(expected, list) else [expected])
            return False
        except (ValueError, TypeError):
            return False


# 全局单例
followup_path_engine = FollowUpPathEngine()
