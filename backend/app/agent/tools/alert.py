"""预警与干预工具 - 预警查询、规则管理、干预方案、健康教育、达标率评估"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def check_alerts(
        days: int = 7,
        severity: Optional[str] = None,
        unread_only: bool = True,
    ) -> str:
        """
        查询最近的健康预警记录

        参数:
        - days: 查询最近多少天的预警，默认7天
        - severity: 过滤严重程度（可选：warning-预警, critical-严重, emergency-紧急），不填则返回全部
        - unread_only: 是否只返回未读预警，默认True

        返回: 预警列表及未读数量
        """
        try:
            from ...models import Alert

            start_date = datetime.now() - timedelta(days=days)

            filters = [
                Alert.user_id == user_id,
                Alert.created_at >= start_date,
            ]
            if severity:
                filters.append(Alert.severity == severity)
            if unread_only:
                filters.append(Alert.is_read == False)

            alerts = db.query(Alert).filter(and_(*filters)).order_by(
                desc(Alert.created_at)
            ).all()

            # 统计未读总数
            unread_count = db.query(Alert).filter(
                and_(Alert.user_id == user_id, Alert.is_read == False)
            ).count()

            results = []
            for a in alerts:
                results.append({
                    "id": a.id,
                    "alert_type": a.alert_type,
                    "severity": a.severity,
                    "title": a.title,
                    "message": a.message,
                    "trigger_value": a.trigger_value,
                    "is_handled": a.is_handled,
                    "created_at": a.created_at.strftime("%Y-%m-%d %H:%M") if a.created_at else None,
                })

            return json.dumps({
                "count": len(results),
                "unread_total": unread_count,
                "alerts": results,
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_alert_rules(
        action: str,
        metric_type: Optional[str] = None,
        condition: Optional[str] = None,
        threshold_value: Optional[float] = None,
        severity: str = "warning",
        rule_id: Optional[int] = None,
    ) -> str:
        """
        管理健康预警规则（创建/查询/删除）

        参数:
        - action: 操作类型（create-创建规则, list-查询规则, delete-删除规则）
        - metric_type: 指标类型（blood_glucose_high-血糖偏高, blood_glucose_low-低血糖, systolic_high-收缩压偏高, diastolic_high-舒张压偏高, heart_rate_high-心率偏高）
        - condition: 条件（gt-大于, lt-小于, gte-大于等于, lte-小于等于）
        - threshold_value: 阈值（如 7.0, 140）
        - severity: 严重程度（warning-预警, critical-严重, emergency-紧急），默认warning
        - rule_id: 规则ID（删除时必填）

        返回: 操作结果
        """
        try:
            from ...models import AlertRule

            if action == "create":
                if not metric_type or not condition or threshold_value is None:
                    return json.dumps({"error": "创建规则需要 metric_type、condition、threshold_value"}, ensure_ascii=False)

                rule = AlertRule(
                    user_id=user_id,
                    metric_type=metric_type,
                    condition=condition,
                    threshold_value=threshold_value,
                    severity=severity,
                    is_active=True,
                )
                db.add(rule)
                db.commit()
                db.refresh(rule)

                return json.dumps({
                    "success": True,
                    "message": f"已创建预警规则：{metric_type} {condition} {threshold_value}",
                    "rule_id": rule.id,
                }, ensure_ascii=False)

            elif action == "list":
                rules = db.query(AlertRule).filter(
                    and_(AlertRule.user_id == user_id, AlertRule.is_active == True)
                ).all()

                if not rules:
                    return json.dumps({"message": "当前没有预警规则", "data": []}, ensure_ascii=False)

                result = []
                for r in rules:
                    result.append({
                        "id": r.id,
                        "metric_type": r.metric_type,
                        "condition": r.condition,
                        "threshold_value": r.threshold_value,
                        "severity": r.severity,
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "delete":
                if not rule_id:
                    return json.dumps({"error": "删除规则需要 rule_id"}, ensure_ascii=False)
                rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
                if not rule:
                    return json.dumps({"error": "规则不存在"}, ensure_ascii=False)
                rule.is_active = False
                db.commit()
                return json.dumps({"success": True, "message": f"已删除规则 #{rule_id}"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def handle_alert(
        alert_id: int,
        action: str = "read",
        handled_note: Optional[str] = None,
    ) -> str:
        """
        处理预警（标记已读/已处理）

        参数:
        - alert_id: 预警记录ID
        - action: 操作（read-标记已读, handle-标记已处理）
        - handled_note: 处理备注（handle时可选）

        返回: 操作结果
        """
        try:
            from ...models import Alert

            alert = db.query(Alert).filter(Alert.id == alert_id).first()
            if not alert:
                return json.dumps({"error": "预警不存在"}, ensure_ascii=False)

            if action == "read":
                alert.is_read = True
                db.commit()
                return json.dumps({"success": True, "message": f"预警 #{alert_id} 已标记为已读"}, ensure_ascii=False)
            elif action == "handle":
                alert.is_read = True
                alert.is_handled = True
                alert.handled_note = handled_note
                db.commit()
                return json.dumps({"success": True, "message": f"预警 #{alert_id} 已处理"}, ensure_ascii=False)
            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def generate_intervention_plan(
        plan_type: str,
        role: str = "doctor",
    ) -> str:
        """
        生成个性化干预方案，收集患者数据并创建干预方案记录

        参数:
        - plan_type: 方案类型（medication-用药干预, diet-饮食干预, exercise-运动干预, comprehensive-综合干预）
        - role: 制定角色（doctor-医生, nutritionist-营养师, health_manager-健康管理师）

        返回: 患者数据上下文和已创建的干预方案记录，LLM应基于返回数据补充具体方案内容
        """
        try:
            from ...models import (
                PatientProfile, User, BloodGlucose, BloodPressure,
                Medication, ExerciseRecord, InterventionPlan,
            )

            # 收集患者数据上下文
            profile = db.query(PatientProfile).filter(
                PatientProfile.user_id == user_id
            ).first()

            user = db.query(User).filter(User.id == user_id).first()

            # 最近血糖
            recent_glucose = db.query(BloodGlucose).filter(
                and_(BloodGlucose.user_id == user_id,
                     BloodGlucose.measured_at >= datetime.now() - timedelta(days=30))
            ).order_by(desc(BloodGlucose.measured_at)).limit(10).all()

            # 最近血压
            recent_bp = db.query(BloodPressure).filter(
                and_(BloodPressure.user_id == user_id,
                     BloodPressure.measured_at >= datetime.now() - timedelta(days=30))
            ).order_by(desc(BloodPressure.measured_at)).limit(10).all()

            # 当前用药
            current_meds = db.query(Medication).filter(
                and_(Medication.user_id == user_id, Medication.is_active == True)
            ).all()

            # 最近运动
            recent_exercise = db.query(ExerciseRecord).filter(
                and_(ExerciseRecord.user_id == user_id,
                     ExerciseRecord.exercise_time >= datetime.now() - timedelta(days=7))
            ).all()

            # 构建上下文
            context = {
                "profile": {
                    "diseases": profile.diseases if profile else [],
                    "risk_level": profile.risk_level if profile else "unknown",
                    "allergy_history": profile.allergy_history if profile else None,
                    "risk_factors": profile.risk_factors if profile else {},
                } if profile else None,
                "glucose_summary": {
                    "count": len(recent_glucose),
                    "avg": round(sum(r.value for r in recent_glucose) / len(recent_glucose), 2) if recent_glucose else None,
                    "latest": recent_glucose[0].value if recent_glucose else None,
                } if recent_glucose else {"count": 0},
                "bp_summary": {
                    "count": len(recent_bp),
                    "avg_systolic": round(sum(r.systolic for r in recent_bp) / len(recent_bp)) if recent_bp else None,
                    "avg_diastolic": round(sum(r.diastolic for r in recent_bp) / len(recent_bp)) if recent_bp else None,
                } if recent_bp else {"count": 0},
                "current_medications": [
                    {"name": m.name, "dosage": m.dosage, "frequency": m.frequency, "purpose": m.purpose}
                    for m in current_meds
                ],
                "exercise_this_week": {
                    "sessions": len(recent_exercise),
                    "total_minutes": sum(r.duration for r in recent_exercise),
                },
            }

            # 生成方案标题
            type_names = {
                "medication": "用药干预方案",
                "diet": "饮食干预方案",
                "exercise": "运动干预方案",
                "comprehensive": "综合干预方案",
            }
            role_names = {
                "doctor": "医生",
                "nutritionist": "营养师",
                "health_manager": "健康管理师",
            }
            title = f"{type_names.get(plan_type, plan_type)} — {role_names.get(role, role)}制定"

            # 根据方案类型生成内容模板
            content_templates = {
                "medication": {"medications": [], "adjustments": [], "monitoring": []},
                "diet": {"daily_calories": None, "meal_plan": [], "restrictions": []},
                "exercise": {"weekly_plan": [], "precautions": [], "goals": []},
                "comprehensive": {
                    "medications": [], "adjustments": [], "monitoring": [],
                    "daily_calories": None, "meal_plan": [], "restrictions": [],
                    "weekly_plan": [], "precautions": [], "goals": [],
                },
            }

            # 创建干预方案记录
            plan = InterventionPlan(
                user_id=user_id,
                role=role,
                creator_name=f"AI-{role_names.get(role, role)}",
                plan_type=plan_type,
                title=title,
                content=content_templates.get(plan_type, {}),
                ai_generated=True,
                status="draft",
                start_date=date.today(),
            )
            db.add(plan)
            db.commit()
            db.refresh(plan)

            return json.dumps({
                "success": True,
                "plan_id": plan.id,
                "title": title,
                "plan_type": plan_type,
                "role": role,
                "patient_context": context,
                "content_template": content_templates.get(plan_type, {}),
                "instruction": "请根据patient_context中的患者数据，生成具体的干预方案内容，填充content_template中的各项字段。",
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def push_health_education(
        title: str,
        content: str,
        category: str = "disease",
        role: str = "health_manager",
    ) -> str:
        """
        向患者推送健康教育内容

        参数:
        - title: 教育内容标题
        - content: 教育内容正文
        - category: 内容分类（medication-用药指导, diet-饮食指导, exercise-运动指导, disease-疾病知识, lifestyle-生活方式）
        - role: 推送角色（doctor-医生, nutritionist-营养师, health_manager-健康管理师）

        返回: 推送结果
        """
        try:
            from ...models import HealthEducation

            education = HealthEducation(
                user_id=user_id,
                title=title,
                content=content,
                category=category,
                pushed_by=role,
            )
            db.add(education)
            db.commit()
            db.refresh(education)

            role_names = {
                "doctor": "医生",
                "nutritionist": "营养师",
                "health_manager": "健康管理师",
            }

            return json.dumps({
                "success": True,
                "message": f"已推送健康教育：{title}",
                "education_id": education.id,
                "category": category,
                "pushed_by": role_names.get(role, role),
                "created_at": education.created_at.strftime("%Y-%m-%d %H:%M") if education.created_at else None,
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_health_education(
        category: Optional[str] = None,
        unread_only: bool = False,
        limit: int = 10,
    ) -> str:
        """
        查询健康教育内容列表

        参数:
        - category: 分类过滤（medication/diet/exercise/disease/lifestyle），不填返回全部
        - unread_only: 是否只返回未读内容
        - limit: 返回数量上限

        返回: 健康教育内容列表
        """
        try:
            from ...models import HealthEducation

            filters = [HealthEducation.user_id == user_id]
            if category:
                filters.append(HealthEducation.category == category)
            if unread_only:
                filters.append(HealthEducation.is_read == False)

            educations = db.query(HealthEducation).filter(
                and_(*filters)
            ).order_by(desc(HealthEducation.created_at)).limit(limit).all()

            if not educations:
                return json.dumps({"message": "暂无健康教育内容", "data": []}, ensure_ascii=False)

            result = []
            for e in educations:
                result.append({
                    "id": e.id,
                    "title": e.title,
                    "category": e.category,
                    "pushed_by": e.pushed_by,
                    "is_read": e.is_read,
                    "created_at": e.created_at.strftime("%Y-%m-%d %H:%M") if e.created_at else None,
                    "content_preview": e.content[:100] + "..." if e.content and len(e.content) > 100 else e.content,
                })
            return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def evaluate_control_rate(period_type: str = "monthly") -> str:
        """
        计算并返回血糖达标率、血压达标率、用药依从性等效果指标（仅查询，不创建记录）

        参数:
        - period_type: 评估周期（weekly-周, monthly-月, quarterly-季），默认monthly

        返回: 各项达标率和综合评分
        """
        try:
            from ...models import BloodGlucose, BloodPressure, MedicationLog

            period_days_map = {"weekly": 7, "monthly": 30, "quarterly": 90}
            days = period_days_map.get(period_type, 30)
            period_end = date.today()
            period_start = period_end - timedelta(days=days)
            start_dt = datetime.combine(period_start, datetime.min.time())

            # 血糖达标率 (空腹 < 7.0 为达标)
            glucose_records = db.query(BloodGlucose).filter(
                and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_dt)
            ).all()
            fasting_records = [r for r in glucose_records if r.measurement_type and r.measurement_type.value == "fasting"]
            glucose_total = len(fasting_records)
            glucose_in_target = sum(1 for r in fasting_records if r.value < 7.0)
            glucose_rate = round(glucose_in_target / glucose_total * 100, 1) if glucose_total > 0 else 0

            # 血压达标率 (< 140/90 为达标)
            bp_records = db.query(BloodPressure).filter(
                and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_dt)
            ).all()
            bp_total = len(bp_records)
            bp_in_target = sum(1 for r in bp_records if r.systolic < 140 and r.diastolic < 90)
            bp_rate = round(bp_in_target / bp_total * 100, 1) if bp_total > 0 else 0

            # 用药依从性
            med_logs = db.query(MedicationLog).filter(
                and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_dt)
            ).all()
            med_total = len(med_logs)
            med_taken = sum(1 for l in med_logs if l.status == "taken")
            med_adherence = round(med_taken / med_total * 100, 1) if med_total > 0 else 0

            # 综合评分 = 血糖达标率*0.3 + 血压达标率*0.3 + 用药依从性*0.4
            overall_score = round(glucose_rate * 0.3 + bp_rate * 0.3 + med_adherence * 0.4, 1)

            # 评价等级
            if overall_score >= 80:
                grade = "优秀"
            elif overall_score >= 60:
                grade = "良好"
            elif overall_score >= 40:
                grade = "一般"
            else:
                grade = "需改善"

            return json.dumps({
                "period_type": period_type,
                "period": f"{period_start} ~ {period_end}",
                "glucose_control": {
                    "total_fasting": glucose_total,
                    "in_target": glucose_in_target,
                    "rate": glucose_rate,
                    "standard": "空腹血糖 < 7.0 mmol/L",
                },
                "bp_control": {
                    "total": bp_total,
                    "in_target": bp_in_target,
                    "rate": bp_rate,
                    "standard": "血压 < 140/90 mmHg",
                },
                "medication_adherence": {
                    "total": med_total,
                    "taken": med_taken,
                    "rate": med_adherence,
                },
                "overall_score": overall_score,
                "grade": grade,
                "summary": f"{period_type}效果评估：血糖达标率{glucose_rate}%，血压达标率{bp_rate}%，"
                           f"用药依从性{med_adherence}%，综合评分{overall_score}分（{grade}）。"
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [
        check_alerts,
        manage_alert_rules,
        handle_alert,
        generate_intervention_plan,
        push_health_education,
        query_health_education,
        evaluate_control_rate,
    ]
