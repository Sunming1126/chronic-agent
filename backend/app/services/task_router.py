"""多角色任务路由 - 根据事件类型自动分发给对应角色"""

from typing import List, Dict
from ..database.base import SessionLocal
from ..models.notification import Notification
from ..models.auth import SysUser, SysRole, sys_user_role
from .ws_manager import ws_manager


# 事件 → 角色路由表
EVENT_ROLE_MAP: Dict[str, List[str]] = {
    "blood_glucose_abnormal": ["doctor", "health_manager"],
    "blood_pressure_abnormal": ["doctor"],
    "diet_inadequate": ["nutritionist"],
    "exercise_insufficient": ["health_manager"],
    "follow_up_overdue": ["health_manager", "doctor"],
    "mental_health_issue": ["health_manager"],
    "abnormal_data": ["doctor", "health_manager"],
    "alert_escalated": ["doctor"],
    "medication_missed": ["health_manager"],
}


class TaskRouter:
    """多角色任务路由器"""

    async def route_event(self, event_type: str, payload: dict):
        """根据事件类型路由到对应角色的用户"""
        roles = EVENT_ROLE_MAP.get(event_type, ["health_manager"])
        user_id = payload.get("user_id")
        summary = payload.get("summary", "")
        risk_level = payload.get("risk_level", "normal")

        # 查找对应角色的用户
        target_users = self._find_users_by_roles(roles)

        for target in target_users:
            await self._send_task_notification(
                target_user_id=target["id"],
                event_type=event_type,
                patient_user_id=user_id,
                summary=summary,
                risk_level=risk_level,
                role=target["role"],
            )

        print(f"[TaskRouter] {event_type} -> {len(target_users)} users ({', '.join(roles)})")

    def _find_users_by_roles(self, roles: List[str]) -> List[dict]:
        """查找拥有指定角色的系统用户"""
        db = SessionLocal()
        try:
            results = []
            for role_name in roles:
                role = db.query(SysRole).filter(SysRole.code == role_name).first()
                if not role:
                    continue
                users = db.query(SysUser).join(
                    sys_user_role,
                    SysUser.id == sys_user_role.c.user_id
                ).filter(
                    sys_user_role.c.role_id == role.id,
                    SysUser.status == 1,
                ).all()
                for user in users:
                    if not any(r["id"] == user.id for r in results):
                        results.append({"id": user.id, "name": user.name, "role": role_name})
            return results
        except Exception as e:
            print(f"[TaskRouter] find users error: {e}")
            return []
        finally:
            db.close()

    async def _send_task_notification(self, target_user_id: int, event_type: str,
                                       patient_user_id: int, summary: str,
                                       risk_level: str, role: str):
        """向目标用户发送任务通知"""
        urgency_map = {"critical": "critical", "high": "high", "normal": "normal"}
        urgency = urgency_map.get(risk_level, "normal")

        event_titles = {
            "blood_glucose_abnormal": "血糖异常",
            "blood_pressure_abnormal": "血压异常",
            "diet_inadequate": "饮食不达标",
            "exercise_insufficient": "运动不足",
            "follow_up_overdue": "随访逾期",
            "mental_health_issue": "心理问题",
            "abnormal_data": "数据异常",
            "alert_escalated": "预警升级",
            "medication_missed": "漏服药物",
        }
        title = event_titles.get(event_type, "待处理任务")

        db = SessionLocal()
        try:
            notification = Notification(
                user_id=target_user_id,
                category="alert",
                title=f"[{role}] {title}",
                message=summary or f"患者(ID:{patient_user_id})需要关注",
                urgency=urgency,
                source="system",
                action={"type": "navigate", "path": "/alerts"},
            )
            db.add(notification)
            db.commit()

            await ws_manager.send_event(target_user_id, "notification", notification.to_dict())
        except Exception as e:
            print(f"[TaskRouter] send notification error: {e}")
            db.rollback()
        finally:
            db.close()


# 全局单例
task_router = TaskRouter()
