"""随访管理工具 - 随访计划、任务、通话记录、时间线、统计、重点人群"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def manage_follow_up(
        action: str,
        patient_name: Optional[str] = None,
        patient_id: Optional[int] = None,
        disease_type: Optional[str] = None,
        frequency: Optional[str] = None,
        plan_name: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 10,
    ) -> str:
        """
        随访计划和记录管理。用于为患者创建长期随访计划并自动生成工作台随访任务。
        当用户说"给XX创建随访计划/随访任务"时优先使用此工具。

        参数:
        - action: 操作类型（create_plan-创建随访计划, list_plans-查询随访计划, list_records-查询随访记录）
        - patient_name: 患者姓名（create_plan时必填，用于定位患者）
        - patient_id: 患者ID（可选，优先使用；未提供时通过patient_name查找）
        - disease_type: 疾病类型（create_plan时必填，如hypertension/diabetes）
        - frequency: 随访频率（create_plan时可选，如monthly/quarterly/biannually，默认quarterly）
        - plan_name: 计划名称（create_plan时可选，自动生成）
        - status: 计划状态过滤（list_plans时可选，如active/completed/paused）
        - limit: 返回记录数量上限（list_records时使用，默认10）

        返回: 操作结果
        """
        try:
            from ...models import FollowUpPlan, FollowUpRecord, PatientProfile
            from ...models import User

            # 解析目标患者ID
            target_patient_id = patient_id
            if not target_patient_id and patient_name:
                patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
                if patient:
                    target_patient_id = patient.id
            if not target_patient_id:
                return json.dumps({"error": "未找到患者，请提供patient_name或patient_id"}, ensure_ascii=False)

            if action == "create_plan":
                if not disease_type:
                    return json.dumps({"error": "创建随访计划需要disease_type参数"}, ensure_ascii=False)

                disease_names = {
                    "hypertension": "高血压",
                    "diabetes": "糖尿病",
                    "chd": "冠心病",
                    "copd": "慢阻肺",
                }
                display_name = disease_names.get(disease_type, disease_type)
                name = plan_name or f"{display_name}随访计划"
                freq = frequency or "quarterly"

                # 计算下次随访日期
                freq_days = {"monthly": 30, "quarterly": 90, "biannually": 180, "annually": 365}
                next_date = date.today() + timedelta(days=freq_days.get(freq, 90))

                # 获取患者风险等级
                profile = db.query(PatientProfile).filter(
                    PatientProfile.user_id == target_patient_id
                ).first()
                risk_level = profile.risk_level if profile else "medium"

                plan = FollowUpPlan(
                    user_id=target_patient_id,
                    plan_name=name,
                    disease_type=disease_type,
                    frequency=freq,
                    risk_level=risk_level,
                    next_follow_date=next_date,
                    status="active",
                )
                db.add(plan)
                db.flush()

                # 自动生成第一条随访任务到工作台
                from ...models import FollowUpTaskItem
                patient = db.query(User).filter(User.id == target_patient_id).first()
                p_name = patient.name if patient else (patient_name or "")
                task_item = FollowUpTaskItem(
                    patient_id=target_patient_id,
                    patient_name=p_name,
                    scheduled_date=next_date,
                    priority="高" if risk_level == "high" else "中",
                    status="待处理",
                    follow_type="电话随访",
                    plan_id=plan.id,
                )
                db.add(task_item)
                db.commit()
                db.refresh(plan)

                return json.dumps({
                    "success": True,
                    "message": f"已为{p_name}创建随访计划：{name}，并生成首次随访任务（{next_date}）",
                    "plan_id": plan.id,
                    "patient_id": target_patient_id,
                    "disease_type": disease_type,
                    "frequency": freq,
                    "next_follow_date": str(next_date),
                    "risk_level": risk_level,
                }, ensure_ascii=False)

            elif action == "list_plans":
                filters = [FollowUpPlan.user_id == target_patient_id]
                if status:
                    filters.append(FollowUpPlan.status == status)

                plans = db.query(FollowUpPlan).filter(
                    and_(*filters)
                ).order_by(desc(FollowUpPlan.created_at)).all()

                if not plans:
                    return json.dumps({"message": "暂无随访计划", "data": []}, ensure_ascii=False)

                results = []
                for p in plans:
                    results.append({
                        "id": p.id,
                        "plan_name": p.plan_name,
                        "disease_type": p.disease_type,
                        "frequency": p.frequency,
                        "risk_level": p.risk_level,
                        "next_follow_date": str(p.next_follow_date) if p.next_follow_date else None,
                        "total_visits": p.total_visits,
                        "completed_visits": p.completed_visits,
                        "status": p.status,
                    })

                return json.dumps({"count": len(results), "data": results}, ensure_ascii=False)

            elif action == "list_records":
                records = db.query(FollowUpRecord).filter(
                    FollowUpRecord.user_id == target_patient_id
                ).order_by(desc(FollowUpRecord.visit_date)).limit(limit).all()

                if not records:
                    return json.dumps({"message": "暂无随访记录", "data": []}, ensure_ascii=False)

                results = []
                for r in records:
                    results.append({
                        "id": r.id,
                        "plan_id": r.plan_id,
                        "visit_date": r.visit_date.strftime("%Y-%m-%d %H:%M") if r.visit_date else None,
                        "visit_type": r.visit_type,
                        "visitor": r.visitor,
                        "vital_signs": r.vital_signs,
                        "symptoms": r.symptoms,
                        "assessment": r.assessment,
                        "ai_suggestion": r.ai_suggestion,
                        "next_follow_date": str(r.next_follow_date) if r.next_follow_date else None,
                        "notes": r.notes,
                    })

                return json.dumps({"count": len(results), "data": results}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}，可选：create_plan/list_plans/list_records"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_followup_tasks(
        disease_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> str:
        """
        查询随访任务配置列表

        参数:
        - disease_type: 疾病类型筛选（如"糖尿病"、"高血压"）
        - status: 状态筛选（active/paused）

        返回: 任务配置列表
        """
        try:
            from ...models import FollowUpTaskConfig

            q = db.query(FollowUpTaskConfig)
            if disease_type:
                q = q.filter(FollowUpTaskConfig.disease_type.ilike(f"%{disease_type}%"))
            if status:
                q = q.filter(FollowUpTaskConfig.status == status)
            configs = q.order_by(FollowUpTaskConfig.id.desc()).limit(20).all()
            result = []
            for c in configs:
                result.append({
                    "id": c.id, "name": c.name, "disease_type": c.disease_type,
                    "follow_type": c.follow_type, "frequency": c.frequency,
                    "assignee": c.assignee_name, "patient_count": c.patient_count,
                    "status": c.status,
                })
            return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_followup_task(
        action: str,
        task_name: Optional[str] = None,
        disease_type: Optional[str] = None,
        follow_type: Optional[str] = None,
        frequency: Optional[str] = None,
        assignee_name: Optional[str] = None,
        task_id: Optional[int] = None,
        patient_name: Optional[str] = None,
        patient_id: Optional[int] = None,
    ) -> str:
        """
        管理随访任务（创建/暂停/恢复）。当指定了患者（patient_name）时，会同时创建任务配置和工作台随访任务。
        适用于"给某患者创建随访任务"的场景。

        参数:
        - action: 操作类型（create/pause/resume）
        - task_name: 任务名称（创建时必填）
        - disease_type: 疾病类型（创建时必填，如"糖尿病"、"高血压"）
        - follow_type: 随访方式（如"电话随访"、"上门随访"、"在线随访"、"门诊复查"）
        - frequency: 频率（如"每周"、"每月"、"每季度"）
        - assignee_name: 执行人姓名
        - task_id: 任务ID（暂停/恢复时必填）
        - patient_name: 患者姓名（创建时提供，会同时生成工作台可见的随访任务）
        - patient_id: 患者ID（可选，优先使用）

        返回: 操作结果
        """
        try:
            from ...models import FollowUpTaskConfig

            if action == "create":
                if not task_name or not disease_type:
                    return json.dumps({"error": "创建任务需要任务名称和疾病类型"}, ensure_ascii=False)
                cfg = FollowUpTaskConfig(
                    name=task_name, disease_type=disease_type,
                    follow_type=follow_type or "电话随访",
                    frequency=frequency or "每月",
                    assignee_name=assignee_name,
                )
                db.add(cfg)
                db.flush()

                # 如果指定了患者，同时生成工作台随访任务
                task_item_msg = ""
                if patient_name or patient_id:
                    from ...models import FollowUpTaskItem, User
                    pid = patient_id
                    if not pid and patient_name:
                        patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
                        if patient:
                            pid = patient.id
                    if pid:
                        p = db.query(User).filter(User.id == pid).first()
                        p_name = p.name if p else (patient_name or "")
                        freq_days = {"每周": 7, "每两周": 14, "每月": 30, "每季度": 90, "每半年": 180}
                        next_date = date.today() + timedelta(days=freq_days.get(frequency or "每季度", 90))
                        task_item = FollowUpTaskItem(
                            patient_id=pid,
                            patient_name=p_name,
                            scheduled_date=next_date,
                            priority="中",
                            status="待处理",
                            follow_type=follow_type or "电话随访",
                            config_id=cfg.id,
                        )
                        db.add(task_item)
                        task_item_msg = f"，并为{p_name}生成首次随访任务（{next_date}），已同步到工作台"
                    else:
                        task_item_msg = f"（未找到患者「{patient_name}」，仅创建了任务配置）"

                db.commit()
                db.refresh(cfg)
                return json.dumps({"success": True, "message": f"已创建随访任务：{task_name}{task_item_msg}", "id": cfg.id}, ensure_ascii=False)
            elif action in ("pause", "resume"):
                if not task_id:
                    return json.dumps({"error": "需要指定task_id"}, ensure_ascii=False)
                cfg = db.query(FollowUpTaskConfig).filter(FollowUpTaskConfig.id == task_id).first()
                if not cfg:
                    return json.dumps({"error": "任务不存在"}, ensure_ascii=False)
                cfg.status = "paused" if action == "pause" else "active"
                db.commit()
                return json.dumps({"success": True, "message": f"任务已{'暂停' if action == 'pause' else '恢复'}"}, ensure_ascii=False)
            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_workload() -> str:
        """
        查询今日随访工作量统计，包括今日任务总数、已完成、进行中、逾期数

        返回: 工作量统计数据
        """
        try:
            from ...models import FollowUpTaskItem

            today = date.today()
            today_total = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.scheduled_date == today).count()
            completed = db.query(FollowUpTaskItem).filter(
                FollowUpTaskItem.scheduled_date == today, FollowUpTaskItem.status == "已完成"
            ).count()
            pending = db.query(FollowUpTaskItem).filter(
                FollowUpTaskItem.scheduled_date == today, FollowUpTaskItem.status == "待处理"
            ).count()
            overdue = db.query(FollowUpTaskItem).filter(
                FollowUpTaskItem.scheduled_date < today, FollowUpTaskItem.status == "待处理"
            ).count()
            return json.dumps({
                "todayTasks": today_total, "completed": completed,
                "inProgress": pending, "overdue": overdue,
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_workstation_tasks(
        status: Optional[str] = None,
        follow_type: Optional[str] = None,
    ) -> str:
        """
        查询今日随访工作站待办任务列表

        参数:
        - status: 状态筛选（待处理/已完成/已逾期）
        - follow_type: 随访类型筛选（电话随访/上门随访等）

        返回: 今日任务列表
        """
        try:
            from ...models import FollowUpTaskItem

            today = date.today()
            q = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.scheduled_date == today)
            if status:
                q = q.filter(FollowUpTaskItem.status == status)
            if follow_type:
                q = q.filter(FollowUpTaskItem.follow_type.ilike(f"%{follow_type}%"))
            items = q.order_by(FollowUpTaskItem.scheduled_time).limit(30).all()
            result = []
            for t in items:
                result.append({
                    "id": t.id, "patient_name": t.patient_name,
                    "scheduled_time": t.scheduled_time, "priority": t.priority,
                    "status": t.status, "follow_type": t.follow_type,
                    "assignee": t.assignee_name,
                })
            return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_call_logs(
        keyword: Optional[str] = None,
        days: int = 7,
    ) -> str:
        """
        查询通话记录

        参数:
        - keyword: 按患者姓名搜索
        - days: 查询最近多少天，默认7天

        返回: 通话记录列表
        """
        try:
            from ...models import CallLog

            start = datetime.now() - timedelta(days=days)
            q = db.query(CallLog).filter(CallLog.call_time >= start)
            if keyword:
                q = q.filter(CallLog.patient_name.ilike(f"%{keyword}%"))
            logs = q.order_by(CallLog.call_time.desc()).limit(20).all()
            result = []
            for c in logs:
                dur_str = f"{c.duration // 60}分{c.duration % 60}秒" if c.duration else "0秒"
                result.append({
                    "id": c.id, "patient_name": c.patient_name,
                    "phone": c.phone, "operator": c.operator_name,
                    "call_time": c.call_time.strftime("%Y-%m-%d %H:%M") if c.call_time else "",
                    "duration": dur_str, "status": c.status, "remark": c.remark,
                })
            return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def create_call_log(
        patient_name: str,
        phone: Optional[str] = None,
        duration: int = 0,
        status: str = "已接通",
        remark: Optional[str] = None,
    ) -> str:
        """
        记录一次电话随访通话

        参数:
        - patient_name: 患者姓名（必填）
        - phone: 手机号
        - duration: 通话时长（秒）
        - status: 通话状态（已接通/未接通/忙线）
        - remark: 备注

        返回: 创建结果
        """
        try:
            from ...models import CallLog, User

            # 尝试查找患者
            patient = db.query(User).filter(User.name == patient_name).first()
            if not patient:
                return json.dumps({"error": f"未找到患者「{patient_name}」，请确认姓名"}, ensure_ascii=False)
            pid = patient.id
            ph = phone or (patient.phone if patient else "")
            log = CallLog(
                patient_id=pid, patient_name=patient_name,
                phone=ph, call_time=datetime.now(),
                duration=duration, status=status, remark=remark,
            )
            db.add(log)
            db.commit()
            db.refresh(log)
            return json.dumps({"success": True, "message": f"已记录与{patient_name}的通话", "id": log.id}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_followup_timeline(
        patient_name: Optional[str] = None,
        patient_id: Optional[int] = None,
    ) -> str:
        """
        查询患者的随访时间线/轨迹

        参数:
        - patient_name: 患者姓名（二选一）
        - patient_id: 患者ID（二选一）

        返回: 随访时间线（包含随访记录、通话记录）
        """
        try:
            from ...models import FollowUpRecord, CallLog, User

            # 确定患者ID
            pid = patient_id
            if not pid and patient_name:
                patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
                if patient:
                    pid = patient.id
            if not pid:
                return json.dumps({"error": "未找到患者"}, ensure_ascii=False)

            events = []
            # 随访记录
            records = db.query(FollowUpRecord).filter(FollowUpRecord.user_id == pid).order_by(FollowUpRecord.visit_date.desc()).limit(10).all()
            for r in records:
                events.append({
                    "date": r.visit_date.strftime("%Y-%m-%d") if r.visit_date else "",
                    "type": r.visit_type or "门诊",
                    "operator": r.visitor or "",
                    "notes": r.notes or "",
                })
            # 通话记录
            calls = db.query(CallLog).filter(CallLog.patient_id == pid).order_by(CallLog.call_time.desc()).limit(10).all()
            for c in calls:
                events.append({
                    "date": c.call_time.strftime("%Y-%m-%d") if c.call_time else "",
                    "type": "电话",
                    "operator": c.operator_name or "",
                    "notes": f"[{c.status}] {c.remark or ''}".strip(),
                })
            events.sort(key=lambda x: x["date"], reverse=True)
            return json.dumps({"patient_id": pid, "count": len(events), "timeline": events[:20]}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_followup_statistics(
        months: int = 6,
    ) -> str:
        """
        查询随访统计数据，包括总量、完成率、类型分布等

        参数:
        - months: 统计最近多少个月，默认6

        返回: 统计数据
        """
        try:
            from ...models import FollowUpTaskItem

            total = db.query(FollowUpTaskItem).count()
            completed = db.query(FollowUpTaskItem).filter(FollowUpTaskItem.status == "已完成").count()
            rate = round(completed / total * 100, 1) if total > 0 else 0

            # 类型分布
            from sqlalchemy import func as sqlfunc
            dist_rows = db.query(
                FollowUpTaskItem.follow_type, sqlfunc.count(FollowUpTaskItem.id)
            ).filter(FollowUpTaskItem.follow_type.isnot(None)).group_by(FollowUpTaskItem.follow_type).all()
            distribution = {r[0]: r[1] for r in dist_rows}

            return json.dumps({
                "totalFollowUps": total, "completedFollowUps": completed,
                "completionRate": rate, "distribution": distribution,
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def query_key_population(
        crowd_name: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> str:
        """
        查询重点人群信息，包括各类人群数量和详情

        参数:
        - crowd_name: 人群分类（如"高血压"、"糖尿病"、"老年人"）
        - risk_level: 风险等级筛选（高风险/中风险/低风险）

        返回: 重点人群统计和列表
        """
        try:
            from ...models import KeyPopulationRecord

            q = db.query(KeyPopulationRecord).filter(KeyPopulationRecord.status == 1)
            if crowd_name:
                q = q.filter(KeyPopulationRecord.crowd_name.ilike(f"%{crowd_name}%"))
            if risk_level:
                q = q.filter(KeyPopulationRecord.risk_level == risk_level)
            total = q.count()
            records = q.order_by(KeyPopulationRecord.id.desc()).limit(20).all()
            result = []
            for r in records:
                result.append({
                    "id": r.id, "name": r.name, "age": r.age,
                    "gender": r.gender, "crowd_name": r.crowd_name,
                    "risk_level": r.risk_level, "mgmt_status": r.mgmt_status,
                    "tags": r.tags or [],
                    "last_visit": r.last_visit_date.strftime("%Y-%m-%d") if r.last_visit_date else None,
                })
            return json.dumps({"total": total, "count": len(result), "data": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [
        manage_follow_up,
        query_followup_tasks,
        manage_followup_task,
        query_workload,
        query_workstation_tasks,
        query_call_logs,
        create_call_log,
        query_followup_timeline,
        query_followup_statistics,
        query_key_population,
    ]
