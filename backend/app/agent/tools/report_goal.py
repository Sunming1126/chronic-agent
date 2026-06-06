"""健康报告与目标工具 - 报告生成、目标管理、进度评估、风险评估"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def generate_health_report(report_type: str = "weekly", days: int = 7) -> str:
        """
        生成健康报告

        参数:
        - report_type: 报告类型（weekly-周报, monthly-月报）
        - days: 报告覆盖天数（周报7天，月报30天）

        返回: 健康报告
        """
        try:
            from ...models import (
                BloodGlucose, BloodPressure, MedicationLog,
                ExerciseRecord, HealthReport,
            )

            if report_type == "monthly":
                days = 30

            start_date = datetime.now() - timedelta(days=days)
            period_start = (datetime.now() - timedelta(days=days)).date()
            period_end = date.today()

            # 血糖
            glucose = db.query(BloodGlucose).filter(
                and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_date)
            ).all()
            glucose_avg = round(sum(r.value for r in glucose) / len(glucose), 2) if glucose else None

            # 血压
            bp = db.query(BloodPressure).filter(
                and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_date)
            ).all()
            bp_avg = f"{round(sum(r.systolic for r in bp)/len(bp))}/{round(sum(r.diastolic for r in bp)/len(bp))}" if bp else None

            # 用药依从性
            med_logs = db.query(MedicationLog).filter(
                and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_date)
            ).all()
            med_rate = round(sum(1 for l in med_logs if l.status == "taken") / len(med_logs) * 100, 1) if med_logs else None

            # 运动
            exercises = db.query(ExerciseRecord).filter(
                and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= start_date)
            ).all()
            total_exercise = sum(r.duration for r in exercises)

            report_text = f"## 健康{('周报' if report_type=='weekly' else '月报')}（{period_start} ~ {period_end}）\n\n"
            report_text += f"### 血糖\n- 平均值：{glucose_avg or '暂无数据'} mmol/L\n- 监测次数：{len(glucose)}次\n\n"
            report_text += f"### 血压\n- 平均值：{bp_avg or '暂无数据'} mmHg\n- 监测次数：{len(bp)}次\n\n"
            report_text += f"### 用药\n- 依从性：{med_rate or '暂无数据'}%\n\n"
            report_text += f"### 运动\n- 总时长：{total_exercise}分钟\n- 运动次数：{len(exercises)}次\n"

            # 保存
            report = HealthReport(
                user_id=user_id,
                report_type=report_type,
                period_start=period_start,
                period_end=period_end,
                summary={"glucose_avg": glucose_avg, "bp_avg": bp_avg,
                         "med_adherence": med_rate, "exercise_min": total_exercise},
                glucose_analysis={"avg": glucose_avg, "count": len(glucose)} if glucose else None,
                pressure_analysis={"avg": bp_avg, "count": len(bp)} if bp else None,
                ai_suggestions=report_text,
                risk_level="low",
            )
            db.add(report)
            db.commit()

            return json.dumps({
                "success": True,
                "report": report_text,
                "summary": {
                    "glucose_avg": glucose_avg,
                    "bp_avg": bp_avg,
                    "medication_adherence": med_rate,
                    "exercise_minutes": total_exercise,
                }
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_health_goal(
        action: str,
        category: Optional[str] = None,
        title: Optional[str] = None,
        target_value: Optional[str] = None,
        unit: Optional[str] = None,
        goal_id: Optional[int] = None,
        status: Optional[str] = None,
        progress: Optional[float] = None,
    ) -> str:
        """
        管理健康目标

        参数:
        - action: 操作（create-创建, list-查询, update-更新）
        - category: 目标类别（blood_glucose/blood_pressure/weight/exercise/diet/medication）
        - title: 目标标题（创建时必填）
        - target_value: 目标值（如"<7.0"）
        - unit: 单位（如"mmol/L"）
        - goal_id: 目标ID（更新时必填）
        - status: 状态（active/achieved/failed/paused）
        - progress: 进度（0-100）

        返回: 操作结果
        """
        try:
            from ...models import HealthGoal

            if action == "create":
                if not title:
                    return json.dumps({"error": "创建目标需要标题"}, ensure_ascii=False)

                goal = HealthGoal(
                    user_id=user_id,
                    category=category or "other",
                    title=title,
                    target_value=target_value,
                    unit=unit,
                    start_date=date.today(),
                )
                db.add(goal)
                db.commit()
                db.refresh(goal)

                return json.dumps({
                    "success": True,
                    "message": f"已创建健康目标：{title}",
                    "goal_id": goal.id,
                }, ensure_ascii=False)

            elif action == "list":
                goals = db.query(HealthGoal).filter(
                    and_(HealthGoal.user_id == user_id, HealthGoal.status == "active")
                ).all()

                if not goals:
                    return json.dumps({"message": "当前没有活跃的健康目标", "data": []}, ensure_ascii=False)

                result = []
                for g in goals:
                    result.append({
                        "id": g.id,
                        "category": g.category,
                        "title": g.title,
                        "target_value": g.target_value,
                        "current_value": g.current_value,
                        "progress": g.progress,
                        "status": g.status,
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "update":
                if not goal_id:
                    return json.dumps({"error": "更新目标需要goal_id"}, ensure_ascii=False)

                goal = db.query(HealthGoal).filter(HealthGoal.id == goal_id).first()
                if not goal:
                    return json.dumps({"error": "目标不存在"}, ensure_ascii=False)

                if status:
                    goal.status = status
                if progress is not None:
                    goal.progress = progress
                if target_value:
                    goal.target_value = target_value

                db.commit()
                return json.dumps({
                    "success": True,
                    "message": f"已更新目标：{goal.title}",
                }, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def evaluate_goal_progress() -> str:
        """
        评估所有健康目标进度，给出建议

        返回: 目标进度评估结果
        """
        try:
            from ...models import HealthGoal

            goals = db.query(HealthGoal).filter(
                and_(HealthGoal.user_id == user_id, HealthGoal.status == "active")
            ).all()

            if not goals:
                return json.dumps({"message": "当前没有活跃的健康目标"}, ensure_ascii=False)

            results = []
            for g in goals:
                results.append({
                    "title": g.title,
                    "category": g.category,
                    "target": g.target_value,
                    "current": g.current_value,
                    "progress": g.progress,
                })

            avg_progress = round(sum(g.progress or 0 for g in goals) / len(goals), 1)

            return json.dumps({
                "total_goals": len(goals),
                "average_progress": avg_progress,
                "goals": results,
                "summary": f"共{len(goals)}个活跃目标，平均进度{avg_progress}%"
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def assess_health_risk() -> str:
        """
        综合风险评估，基于血糖控制、血压控制、BMI、运动量、用药依从性

        返回: 综合风险评估结果
        """
        try:
            from ...models import BloodGlucose, BloodPressure, ExerciseRecord, MedicationLog

            now = datetime.now()
            thirty_days = now - timedelta(days=30)
            seven_days = now - timedelta(days=7)

            scores = {}

            # 血糖
            glucose = db.query(BloodGlucose).filter(
                and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= thirty_days)
            ).all()
            if glucose:
                avg = sum(r.value for r in glucose) / len(glucose)
                if avg <= 7.0:
                    scores["blood_glucose"] = {"score": 90, "detail": f"控制良好({round(avg,1)})"}
                elif avg <= 8.5:
                    scores["blood_glucose"] = {"score": 70, "detail": f"一般({round(avg,1)})"}
                else:
                    scores["blood_glucose"] = {"score": 40, "detail": f"较差({round(avg,1)})"}
            else:
                scores["blood_glucose"] = {"score": 50, "detail": "暂无数据"}

            # 血压
            bp = db.query(BloodPressure).filter(
                and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= thirty_days)
            ).all()
            if bp:
                avg_sys = sum(r.systolic for r in bp) / len(bp)
                if avg_sys < 130:
                    scores["blood_pressure"] = {"score": 90, "detail": f"良好({round(avg_sys)})"}
                elif avg_sys < 140:
                    scores["blood_pressure"] = {"score": 70, "detail": f"一般({round(avg_sys)})"}
                else:
                    scores["blood_pressure"] = {"score": 40, "detail": f"偏高({round(avg_sys)})"}
            else:
                scores["blood_pressure"] = {"score": 50, "detail": "暂无数据"}

            # 运动
            exercises = db.query(ExerciseRecord).filter(
                and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= seven_days)
            ).all()
            total_min = sum(r.duration for r in exercises)
            if total_min >= 150:
                scores["exercise"] = {"score": 90, "detail": f"达标({total_min}分钟/周)"}
            elif total_min >= 90:
                scores["exercise"] = {"score": 65, "detail": f"不足({total_min}分钟/周)"}
            else:
                scores["exercise"] = {"score": 40, "detail": f"严重不足({total_min}分钟/周)"}

            # 用药依从性
            logs = db.query(MedicationLog).filter(
                and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= seven_days)
            ).all()
            if logs:
                rate = sum(1 for l in logs if l.status == "taken") / len(logs) * 100
                if rate >= 90:
                    scores["medication"] = {"score": 90, "detail": f"良好({round(rate,1)}%)"}
                elif rate >= 70:
                    scores["medication"] = {"score": 60, "detail": f"一般({round(rate,1)}%)"}
                else:
                    scores["medication"] = {"score": 30, "detail": f"差({round(rate,1)}%)"}
            else:
                scores["medication"] = {"score": 70, "detail": "暂无记录"}

            overall = round(sum(s["score"] for s in scores.values()) / len(scores), 1)

            if overall >= 80:
                risk = "low"
                summary = "整体健康状况良好"
            elif overall >= 60:
                risk = "medium"
                summary = "存在一定风险，建议加强管理"
            else:
                risk = "high"
                summary = "风险较高，建议尽快咨询医生"

            return json.dumps({
                "overall_score": overall,
                "risk_level": risk,
                "summary": summary,
                "details": scores,
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [
        generate_health_report,
        manage_health_goal,
        evaluate_goal_progress,
        assess_health_risk,
    ]
