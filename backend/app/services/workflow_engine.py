"""工作流引擎 - 定义和执行自动化链路"""

import traceback
from typing import Dict, Any, List, Optional
from datetime import datetime

from ..database.base import SessionLocal
from ..models.system_event import SystemEvent


# 工作流步骤定义
WORKFLOWS = {
    "abnormal_data_response": {
        "name": "异常数据响应",
        "description": "数据异常 -> 创建预警 -> 评估严重性 -> 生成干预 -> 推送宣教 -> 调整随访 -> 通知团队",
        "steps": [
            "create_alert",
            "assess_severity",
            "generate_intervention",
            "push_education",
            "schedule_follow_up",
            "notify_care_team",
        ],
    },
    "follow_up_lifecycle": {
        "name": "随访生命周期",
        "description": "随访逾期 -> AI审查 -> 创建提醒 -> 通知医生 -> 48h无响应自动重排",
        "steps": [
            "ai_review_patient",
            "generate_reminder",
            "notify_doctor",
            "auto_reschedule",
        ],
    },
    "patient_self_management": {
        "name": "患者自管理",
        "description": "每日: 检查数据空白 -> 推送测量提醒 -> 推送宣教 -> 提醒服药",
        "steps": [
            "check_data_gaps",
            "push_measurement_reminder",
            "push_education_article",
            "check_medication_time",
        ],
    },
}


class WorkflowEngine:
    """工作流执行引擎"""

    def __init__(self):
        self._step_handlers = {}
        self._register_steps()

    def _register_steps(self):
        """注册所有步骤处理器"""
        self._step_handlers = {
            "create_alert": self._step_create_alert,
            "assess_severity": self._step_assess_severity,
            "generate_intervention": self._step_generate_intervention,
            "push_education": self._step_push_education,
            "schedule_follow_up": self._step_schedule_follow_up,
            "notify_care_team": self._step_notify_care_team,
            "ai_review_patient": self._step_ai_review_patient,
            "generate_reminder": self._step_generate_reminder,
            "notify_doctor": self._step_notify_doctor,
            "auto_reschedule": self._step_auto_reschedule,
            "check_data_gaps": self._step_check_data_gaps,
            "push_measurement_reminder": self._step_push_measurement_reminder,
            "push_education_article": self._step_push_education_article,
            "check_medication_time": self._step_check_medication_time,
        }

    async def execute(self, workflow_id: str, context: dict) -> dict:
        """执行工作流"""
        workflow = WORKFLOWS.get(workflow_id)
        if not workflow:
            return {"success": False, "error": f"Unknown workflow: {workflow_id}"}

        print(f"[Workflow] starting: {workflow['name']}")
        results = []
        current_context = {**context}

        for step_name in workflow["steps"]:
            handler = self._step_handlers.get(step_name)
            if not handler:
                print(f"[Workflow] unknown step: {step_name}, skipping")
                continue

            try:
                step_result = await handler(current_context)
                results.append({"step": step_name, "result": step_result, "status": "success"})
                # 将步骤结果合并到上下文中供后续步骤使用
                if isinstance(step_result, dict):
                    current_context.update(step_result)
            except Exception as e:
                print(f"[Workflow] step {step_name} error: {e}")
                traceback.print_exc()
                results.append({"step": step_name, "error": str(e), "status": "error"})
                # 非关键步骤出错继续执行
                if step_name in ("create_alert", "ai_review_patient"):
                    break  # 关键步骤出错时终止

        # 记录工作流执行日志
        self._log_workflow(workflow_id, context, results)

        return {
            "success": all(r["status"] == "success" for r in results),
            "workflow": workflow_id,
            "steps": results,
        }

    def _log_workflow(self, workflow_id: str, context: dict, results: list):
        db = SessionLocal()
        try:
            event = SystemEvent(
                event_type=f"workflow.{workflow_id}",
                source="workflow_engine",
                target_user_id=context.get("user_id"),
                payload={"steps": [{"step": r["step"], "status": r["status"]} for r in results]},
                result="success" if all(r["status"] == "success" for r in results) else "partial",
            )
            db.add(event)
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()

    # ==================== 步骤实现 ====================

    async def _step_create_alert(self, ctx: dict) -> dict:
        """创建预警"""
        from .event_bus import event_bus, EVENT_HEALTH_DATA_CREATED
        # 预警已经在 event_handler 中创建，这里确保流程上下文传递
        return {"alert_created": True}

    async def _step_assess_severity(self, ctx: dict) -> dict:
        """评估严重性"""
        from ..agent.system_invoker import SystemAgentInvoker
        user_id = ctx.get("user_id")
        if not user_id:
            return {"severity_assessed": False}

        result = await SystemAgentInvoker().review_patient(
            user_id=user_id,
            trigger="alert_escalation",
            context=ctx,
        )
        return {
            "severity_assessed": True,
            "ai_risk_level": result.get("risk_level", "normal"),
            "ai_summary": result.get("summary", ""),
            "ai_suggestions": result.get("suggestions", []),
        }

    async def _step_generate_intervention(self, ctx: dict) -> dict:
        """生成干预方案"""
        risk_level = ctx.get("ai_risk_level", "normal")
        if risk_level not in ("high", "critical"):
            return {"intervention_needed": False}

        user_id = ctx.get("user_id")
        db = SessionLocal()
        try:
            from ..models.intervention import InterventionPlan
            suggestions = ctx.get("ai_suggestions", [])
            plan = InterventionPlan(
                user_id=user_id,
                plan_type="immediate",
                role="doctor",
                title="系统自动生成的干预方案",
                content={"summary": ctx.get("ai_summary", ""), "suggestions": suggestions},
                ai_generated=True,
                status="pending",
            )
            db.add(plan)
            db.commit()
            return {"intervention_needed": True, "intervention_id": plan.id}
        except Exception as e:
            db.rollback()
            return {"intervention_needed": False, "error": str(e)}
        finally:
            db.close()

    async def _step_push_education(self, ctx: dict) -> dict:
        """推送宣教内容"""
        from .education_engine import education_engine
        user_id = ctx.get("user_id")
        if not user_id:
            return {"education_pushed": False}

        result = await education_engine.push_for_user(user_id)
        return {"education_pushed": result.get("pushed", False)}

    async def _step_schedule_follow_up(self, ctx: dict) -> dict:
        """调整随访计划"""
        risk_level = ctx.get("ai_risk_level", "normal")
        if risk_level not in ("high", "critical"):
            return {"follow_up_adjusted": False}

        user_id = ctx.get("user_id")
        db = SessionLocal()
        try:
            from ..models.follow_up import FollowUpPlan
            from datetime import date, timedelta
            plan = db.query(FollowUpPlan).filter(
                FollowUpPlan.user_id == user_id,
                FollowUpPlan.status == "active",
            ).first()
            if plan:
                # 高危患者提前随访
                days = 3 if risk_level == "critical" else 7
                plan.next_follow_date = date.today() + timedelta(days=days)
                db.commit()
                return {"follow_up_adjusted": True, "next_date": str(plan.next_follow_date)}
        except Exception:
            db.rollback()
        finally:
            db.close()
        return {"follow_up_adjusted": False}

    async def _step_notify_care_team(self, ctx: dict) -> dict:
        """通知医护团队"""
        from .task_router import task_router
        user_id = ctx.get("user_id")
        event_type = ctx.get("event_type", "abnormal_data")

        if not user_id:
            return {"team_notified": False}

        await task_router.route_event(event_type, {
            "user_id": user_id,
            "summary": ctx.get("ai_summary", ""),
            "risk_level": ctx.get("ai_risk_level", "normal"),
        })
        return {"team_notified": True}

    async def _step_ai_review_patient(self, ctx: dict) -> dict:
        """AI 审查患者"""
        from ..agent.system_invoker import SystemAgentInvoker
        user_id = ctx.get("user_id")
        result = await SystemAgentInvoker().review_patient(
            user_id=user_id,
            trigger=ctx.get("trigger", "daily_summary"),
            context=ctx,
        )
        return {
            "ai_reviewed": True,
            "ai_summary": result.get("summary", ""),
            "ai_risk_level": result.get("risk_level", "normal"),
            "ai_suggestions": result.get("suggestions", []),
            "needs_human_review": result.get("needs_human_review", False),
        }

    async def _step_generate_reminder(self, ctx: dict) -> dict:
        """生成提醒"""
        from ..models.notification import Notification
        from .ws_manager import ws_manager
        user_id = ctx.get("user_id")
        db = SessionLocal()
        try:
            notification = Notification(
                user_id=user_id,
                category="follow_up",
                title="随访提醒",
                message=ctx.get("ai_summary", "请安排随访"),
                urgency=ctx.get("ai_risk_level", "normal"),
                source="agent",
                action={"type": "navigate", "path": "/followup-records"},
            )
            db.add(notification)
            db.commit()
            await ws_manager.send_event(user_id, "notification", notification.to_dict())
            return {"reminder_created": True}
        except Exception:
            db.rollback()
            return {"reminder_created": False}
        finally:
            db.close()

    async def _step_notify_doctor(self, ctx: dict) -> dict:
        """通知医生"""
        from .ws_manager import ws_manager
        user_id = ctx.get("user_id")
        # 在实际系统中这里应该查找患者的管理医生
        await ws_manager.send_event(user_id, "notification", {
            "title": "随访任务",
            "message": ctx.get("ai_summary", "患者需要安排随访"),
            "urgency": ctx.get("ai_risk_level", "normal"),
        })
        return {"doctor_notified": True}

    async def _step_auto_reschedule(self, ctx: dict) -> dict:
        """自动重排（48h无响应时由调度器触发）"""
        # 这个步骤在工作流中标记需要重排，实际重排由调度器后续执行
        return {"reschedule_flagged": True}

    async def _step_check_data_gaps(self, ctx: dict) -> dict:
        """检查数据空白"""
        from ..models.health_data import HealthData
        from datetime import datetime, timedelta
        user_id = ctx.get("user_id")
        db = SessionLocal()
        try:
            today_start = datetime.now().replace(hour=0, minute=0, second=0)
            count = db.query(HealthData).filter(
                HealthData.user_id == user_id,
                HealthData.measured_at >= today_start,
            ).count()
            return {"has_data_today": count > 0, "data_count": count}
        finally:
            db.close()

    async def _step_push_measurement_reminder(self, ctx: dict) -> dict:
        """推送测量提醒"""
        if ctx.get("has_data_today", True):
            return {"reminder_pushed": False, "reason": "already_has_data"}

        from ..models.notification import Notification
        from ..models.ai_preference import AiPreference
        from .ws_manager import ws_manager
        user_id = ctx.get("user_id")

        # 检查用户偏好
        db_check = SessionLocal()
        try:
            pref = db_check.query(AiPreference).filter(AiPreference.user_id == user_id).first()
            if pref and (not pref.auto_drive_enabled or not pref.measurement_reminder):
                return {"reminder_pushed": False, "reason": "user_disabled"}
        finally:
            db_check.close()
        disease_type = ctx.get("disease_type", "")

        metric_name = "血糖" if "糖尿病" in disease_type else "血压" if "高血压" in disease_type else "健康数据"
        message = f"您今日尚未测量{metric_name}，请及时记录。规律监测有助于更好地管理您的健康。"

        db = SessionLocal()
        try:
            notification = Notification(
                user_id=user_id,
                category="medication",
                title=f"测量提醒: {metric_name}",
                message=message,
                urgency="normal",
                source="system",
            )
            db.add(notification)
            db.commit()
            await ws_manager.send_event(user_id, "notification", notification.to_dict())
            return {"reminder_pushed": True}
        except Exception:
            db.rollback()
            return {"reminder_pushed": False}
        finally:
            db.close()

    async def _step_push_education_article(self, ctx: dict) -> dict:
        """推送宣教文章"""
        from ..models.ai_preference import AiPreference
        user_id = ctx.get("user_id")

        # 检查用户偏好
        db_check = SessionLocal()
        try:
            pref = db_check.query(AiPreference).filter(AiPreference.user_id == user_id).first()
            if pref and (not pref.auto_drive_enabled or not pref.education_push):
                return {"education_pushed": False, "reason": "user_disabled"}
        finally:
            db_check.close()

        from .education_engine import education_engine
        result = await education_engine.push_for_user(user_id)
        return {"education_pushed": result.get("pushed", False)}

    async def _step_check_medication_time(self, ctx: dict) -> dict:
        """检查服药时间"""
        from ..models.medication import Medication, MedicationLog
        from ..models.ai_preference import AiPreference
        from datetime import datetime
        user_id = ctx.get("user_id")

        # 检查用户偏好
        db_check = SessionLocal()
        try:
            pref = db_check.query(AiPreference).filter(AiPreference.user_id == user_id).first()
            if pref and (not pref.auto_drive_enabled or not pref.medication_reminder):
                return {"medication_check": False, "reason": "user_disabled"}
        finally:
            db_check.close()
        db = SessionLocal()
        try:
            active_meds = db.query(Medication).filter(
                Medication.user_id == user_id,
                Medication.is_active == True,
            ).all()

            if not active_meds:
                return {"medication_check": False, "reason": "no_active_meds"}

            today_start = datetime.now().replace(hour=0, minute=0, second=0)
            today_logs = db.query(MedicationLog).filter(
                MedicationLog.user_id == user_id,
                MedicationLog.taken_time >= today_start,
            ).count()

            if today_logs < len(active_meds):
                from ..models.notification import Notification
                from .ws_manager import ws_manager
                med_names = ", ".join(m.name for m in active_meds[:3])
                notification = Notification(
                    user_id=user_id,
                    category="medication",
                    title="服药提醒",
                    message=f"请记得按时服用: {med_names}",
                    urgency="normal",
                    source="system",
                )
                db.add(notification)
                db.commit()
                await ws_manager.send_event(user_id, "notification", notification.to_dict())
                return {"medication_reminder_sent": True}

            return {"medication_check": True, "all_taken": True}
        except Exception:
            db.rollback()
            return {"medication_check": False}
        finally:
            db.close()


# 全局单例
workflow_engine = WorkflowEngine()
