"""导航与提醒工具 - 页面跳转、健康提醒创建"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    # 支持 patient_id 的个案页面
    PATIENT_PAGES = {
        "health_data", "health.data", "health_report", "health.report",
        "health_goal", "health.goal", "health_edu", "health.edu",
        "evaluation", "alert.evaluation", "intervention", "alert.intervention",
        "device_mgmt", "device.list", "followup_records", "followup.records",
        "patient_profile", "patient.profile",
    }

    @tool
    def navigate_to_page(
        page: str,
        reason: Optional[str] = None,
        params: Optional[str] = None,
        patient_name: Optional[str] = None,
    ) -> str:
        """引导用户跳转到系统页面，适合图表查看、复杂表单、批量操作等GUI场景。

        参数:
        - page: 页面标识。健康类: home/dashboard/health_data/health_report/health_goal/exercise_mgmt/diet_guide
          档案类: patient_profile/exam_archive/followup_records 预警类: alerts/monitor_screen/risk_map
          管理类: intervention/health_edu/device_mgmt/evaluation/stats_report
          系统类: sys_user/sys_role/sys_menu/workstation/chat
        - reason: 跳转原因说明
        - params: 可选JSON参数字符串，页面自动应用筛选/切Tab/打开弹框。支持四类参数:
          patient_id(指定患者), keyword(搜索), tab(切标签), action(打开弹框)。各页面支持:
          * 个案页面通用: patient_id(患者ID) — health_data/health_report/health_goal/health_edu/evaluation/intervention/device_mgmt/followup_records/patient_profile
          * patient_mgmt: keyword, disease_type(diabetes/hypertension/both)
          * workstation: keyword, status(待处理/已完成)
          * alerts: tab(all/unread/emergency/handled)
          * health_data: tab(glucose/pressure/weight/medication/diet/exercise), action(add_glucose/add_pressure/add_weight/add_med/add_diet/add_exercise)
          * followup_records: tab(plans/records), action(create_plan/create_record)
          * followup_stats: tab(trend/distribution/ranking)
          * evaluation: tab(individual/kpi)
          * exam_archive: keyword, action(view_detail: 搜索后自动打开第一条详情)
          * knowledge_base: keyword, disease_type, action(create)
          * batch_message: tab(jobs/templates), action(create_job/create_template)
          * questionnaire: type(followup/satisfaction/screening/assessment), status(draft/published), action(create)
          * satisfaction: action(create)
          * blacklist: keyword, type(all/death/lost_contact/refused), action(add)
          * diet_guide: tab(plans/analysis)
        - patient_name: 目标患者姓名（可选）。传入后自动查找患者ID并注入params.patient_id，**导航到个案页面时务必传入**
        """
        from ._navigation_map import resolve_page, PAGE_ROUTES_MAP

        route_info = resolve_page(page)
        if not route_info:
            available = ", ".join(PAGE_ROUTES_MAP.keys())
            return json.dumps({"error": f"未知页面: {page}，可选: {available}"}, ensure_ascii=False)

        query_params = {}
        if params:
            try:
                query_params = json.loads(params)
            except:
                query_params = {}

        # 自动通过 patient_name 查找 patient_id 并注入 params
        if patient_name and "patient_id" not in query_params:
            from ...models.user import User
            patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
            if patient:
                query_params["patient_id"] = patient.id
            else:
                return json.dumps({"error": f"未找到患者「{patient_name}」，无法导航"}, ensure_ascii=False)

        return json.dumps({
            "__navigation__": True,
            "auto_navigate": True,
            "path": route_info["path"],
            "title": route_info["title"],
            "reason": reason or f"为您打开{route_info['title']}页面",
            "params": query_params,
        }, ensure_ascii=False)

    @tool
    def create_reminder(
        title: str,
        reminder_type: str,
        remind_time: str,
        content: Optional[str] = None,
        is_recurring: bool = False,
        recurrence_pattern: Optional[str] = None,
    ) -> str:
        """
        创建健康提醒

        参数:
        - title: 提醒标题
        - reminder_type: 提醒类型（medication-用药, measurement-测量, exercise-运动, checkup-复查）
        - remind_time: 提醒时间，格式：YYYY-MM-DD HH:MM:SS 或 YYYY-MM-DD HH:MM 或 HH:MM（今天）
        - content: 提醒内容（可选）
        - is_recurring: 是否重复（可选）
        - recurrence_pattern: 重复模式（daily-每天, weekly-每周, monthly-每月）

        返回: 创建结果
        """
        try:
            from ...models import Reminder
            from ...models.reminder import ReminderType

            remind_at = None

            if ":" in remind_time and "-" not in remind_time:
                time_parts = remind_time.split(":")
                now = datetime.now()
                remind_at = now.replace(
                    hour=int(time_parts[0]),
                    minute=int(time_parts[1]),
                    second=int(time_parts[2]) if len(time_parts) > 2 else 0,
                    microsecond=0
                )
                if remind_at < now:
                    remind_at = remind_at + timedelta(days=1)
            else:
                formats = [
                    "%Y-%m-%d %H:%M:%S",
                    "%Y-%m-%d %H:%M",
                    "%Y/%m/%d %H:%M:%S",
                    "%Y/%m/%d %H:%M"
                ]

                for fmt in formats:
                    try:
                        remind_at = datetime.strptime(remind_time, fmt)
                        break
                    except ValueError:
                        continue

                if remind_at is None:
                    raise ValueError(f"无法解析时间格式：{remind_time}，请使用 YYYY-MM-DD HH:MM 或 HH:MM 格式")

            type_map = {
                "medication": ReminderType.MEDICATION,
                "measurement": ReminderType.MEASUREMENT,
                "exercise": ReminderType.EXERCISE,
                "checkup": ReminderType.CHECKUP,
                "用药": ReminderType.MEDICATION,
                "测量": ReminderType.MEASUREMENT,
                "运动": ReminderType.EXERCISE,
                "复查": ReminderType.CHECKUP,
            }

            reminder = Reminder(
                user_id=user_id,
                reminder_type=type_map.get(reminder_type.lower(), ReminderType.CUSTOM),
                title=title,
                content=content,
                remind_at=remind_at,
                is_recurring=is_recurring,
                recurrence_pattern=recurrence_pattern,
            )

            db.add(reminder)
            db.commit()
            db.refresh(reminder)

            return json.dumps({
                "success": True,
                "message": f"已创建提醒：{title}",
                "remind_at": remind_at.strftime("%Y-%m-%d %H:%M:%S"),
                "is_recurring": is_recurring,
                "recurrence_pattern": recurrence_pattern,
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({
                "success": False,
                "error": f"创建提醒失败：{str(e)}"
            }, ensure_ascii=False)

    return [
        navigate_to_page,
        create_reminder,
    ]
