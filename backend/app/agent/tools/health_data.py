"""健康数据工具 - 查询、分析、录入健康数据"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def query_health_data(data_type: str, days: int = 7, limit: int = 10) -> str:
        """
        查询用户的健康数据

        参数:
        - data_type: 数据类型，可选值：blood_glucose(血糖), blood_pressure(血压), weight(体重)
        - days: 查询最近多少天的数据，默认7天
        - limit: 最多返回多少条记录，默认10条

        返回: JSON格式的健康数据列表
        """
        try:
            from ...models import BloodGlucose, BloodPressure, Weight
            start_date = datetime.now() - timedelta(days=days)

            if data_type == "blood_glucose":
                query = db.query(BloodGlucose).filter(
                    and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_date)
                ).order_by(desc(BloodGlucose.measured_at)).limit(limit)
                results = []
                for record in query:
                    results.append({
                        "date": record.measured_at.strftime("%Y-%m-%d %H:%M"),
                        "value": record.value,
                        "type": record.measurement_type.value,
                        "unit": "mmol/L",
                        "notes": record.notes
                    })
            elif data_type == "blood_pressure":
                query = db.query(BloodPressure).filter(
                    and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_date)
                ).order_by(desc(BloodPressure.measured_at)).limit(limit)
                results = []
                for record in query:
                    results.append({
                        "date": record.measured_at.strftime("%Y-%m-%d %H:%M"),
                        "systolic": record.systolic,
                        "diastolic": record.diastolic,
                        "heart_rate": record.heart_rate,
                        "notes": record.notes
                    })
            elif data_type == "weight":
                query = db.query(Weight).filter(
                    and_(Weight.user_id == user_id, Weight.measured_at >= start_date)
                ).order_by(desc(Weight.measured_at)).limit(limit)
                results = []
                for record in query:
                    results.append({
                        "date": record.measured_at.strftime("%Y-%m-%d %H:%M"),
                        "value": record.value,
                        "bmi": record.bmi,
                        "unit": "kg",
                        "notes": record.notes
                    })
            else:
                return json.dumps({"error": f"不支持的数据类型: {data_type}"}, ensure_ascii=False)

            if not results:
                return json.dumps({"message": f"最近{days}天没有{data_type}数据", "data": []}, ensure_ascii=False)

            return json.dumps({"data_type": data_type, "count": len(results), "data": results}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def analyze_health_trend(data_type: str, days: int = 30) -> str:
        """
        分析健康数据趋势

        参数:
        - data_type: 数据类型（blood_glucose, blood_pressure, weight）
        - days: 分析最近多少天的数据

        返回: 趋势分析结果
        """
        try:
            from ...models import BloodGlucose, BloodPressure, Weight
            start_date = datetime.now() - timedelta(days=days)

            if data_type == "blood_glucose":
                records = db.query(BloodGlucose).filter(
                    and_(BloodGlucose.user_id == user_id, BloodGlucose.measured_at >= start_date)
                ).order_by(BloodGlucose.measured_at).all()

                if not records:
                    return json.dumps({"message": "没有足够的数据进行分析"}, ensure_ascii=False)

                values = [r.value for r in records]
                avg = sum(values) / len(values)
                max_val = max(values)
                min_val = min(values)

                if len(values) >= 2:
                    first_half = values[:len(values)//2]
                    second_half = values[len(values)//2:]
                    avg_first = sum(first_half) / len(first_half)
                    avg_second = sum(second_half) / len(second_half)
                    if avg_second > avg_first + 0.5:
                        trend = "上升"
                    elif avg_second < avg_first - 0.5:
                        trend = "下降"
                    else:
                        trend = "平稳"
                else:
                    trend = "数据不足"

                high_count = sum(1 for v in values if v > 7.0)
                low_count = sum(1 for v in values if v < 3.9)

                return json.dumps({
                    "data_type": "血糖", "period": f"最近{days}天",
                    "count": len(values), "average": round(avg, 2),
                    "max": max_val, "min": min_val, "trend": trend,
                    "high_count": high_count, "low_count": low_count,
                    "analysis": f"平均血糖{round(avg, 2)}mmol/L，趋势{trend}。有{high_count}次偏高，{low_count}次偏低。"
                }, ensure_ascii=False)

            elif data_type == "blood_pressure":
                records = db.query(BloodPressure).filter(
                    and_(BloodPressure.user_id == user_id, BloodPressure.measured_at >= start_date)
                ).order_by(BloodPressure.measured_at).all()

                if not records:
                    return json.dumps({"message": "没有足够的数据进行分析"}, ensure_ascii=False)

                systolic_values = [r.systolic for r in records]
                diastolic_values = [r.diastolic for r in records]
                avg_sys = sum(systolic_values) / len(systolic_values)
                avg_dia = sum(diastolic_values) / len(diastolic_values)
                high_count = sum(1 for s, d in zip(systolic_values, diastolic_values) if s >= 140 or d >= 90)

                return json.dumps({
                    "data_type": "血压", "period": f"最近{days}天",
                    "count": len(records),
                    "average_systolic": round(avg_sys, 1),
                    "average_diastolic": round(avg_dia, 1),
                    "high_count": high_count,
                    "analysis": f"平均血压{round(avg_sys, 1)}/{round(avg_dia, 1)}mmHg，有{high_count}次超标。"
                }, ensure_ascii=False)
            elif data_type == "weight":
                records = db.query(Weight).filter(
                    and_(Weight.user_id == user_id, Weight.measured_at >= start_date)
                ).order_by(Weight.measured_at).all()

                if not records:
                    return json.dumps({"message": "没有足够的数据进行分析"}, ensure_ascii=False)

                values = [r.value for r in records]
                avg = sum(values) / len(values)
                max_val = max(values)
                min_val = min(values)

                if len(values) >= 2:
                    first_half = values[:len(values)//2]
                    second_half = values[len(values)//2:]
                    avg_first = sum(first_half) / len(first_half)
                    avg_second = sum(second_half) / len(second_half)
                    if avg_second > avg_first + 0.5:
                        trend = "上升"
                    elif avg_second < avg_first - 0.5:
                        trend = "下降"
                    else:
                        trend = "平稳"
                else:
                    trend = "数据不足"

                return json.dumps({
                    "data_type": "体重", "period": f"最近{days}天",
                    "count": len(values), "average": round(avg, 2),
                    "max": max_val, "min": min_val, "trend": trend,
                    "analysis": f"平均体重{round(avg, 2)}kg，趋势{trend}。"
                }, ensure_ascii=False)

            else:
                return json.dumps({"error": "不支持的数据类型"}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def record_health_data(
        data_type: str,
        value: Optional[float] = None,
        systolic: Optional[int] = None,
        diastolic: Optional[int] = None,
        heart_rate: Optional[int] = None,
        measurement_type: Optional[str] = None,
        bmi: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> str:
        """
        录入健康数据（血糖/血压/体重），对应页面上的数据录入表单

        参数:
        - data_type: 数据类型（blood_glucose-血糖, blood_pressure-血压, weight-体重）
        - value: 数值（血糖值mmol/L 或 体重kg）
        - systolic: 收缩压（血压时必填）
        - diastolic: 舒张压（血压时必填）
        - heart_rate: 心率（血压时可选）
        - measurement_type: 测量时机（fasting-空腹, before_meal-餐前, after_meal-餐后, random-随机, bedtime-睡前），血糖时使用
        - bmi: BMI值（体重时可选，系统可自动计算）
        - notes: 备注

        返回: 录入结果
        """
        try:
            from ...models import BloodGlucose, BloodPressure, Weight, User
            from ...models.health_data import MeasurementType

            if data_type == "blood_glucose":
                if value is None:
                    return json.dumps({"error": "血糖录入需要 value 参数"}, ensure_ascii=False)
                mt = MeasurementType.RANDOM
                if measurement_type:
                    mt_map = {
                        "fasting": MeasurementType.FASTING,
                        "before_meal": MeasurementType.BEFORE_MEAL,
                        "after_meal": MeasurementType.AFTER_MEAL,
                        "random": MeasurementType.RANDOM,
                        "bedtime": MeasurementType.BEFORE_SLEEP,
                        "before_sleep": MeasurementType.BEFORE_SLEEP,
                    }
                    mt = mt_map.get(measurement_type, MeasurementType.RANDOM)
                record = BloodGlucose(user_id=user_id, value=value, measurement_type=mt, measured_at=datetime.now(), notes=notes)
                db.add(record)
                db.commit()
                warning = ""
                if value < 3.9:
                    warning = " 注意：血糖偏低，请及时补充糖分！"
                elif value > 11.1:
                    warning = " 注意：血糖偏高，建议咨询医生！"
                return json.dumps({"success": True, "message": f"已录入血糖 {value} mmol/L" + warning, "value": value, "measurement_type": measurement_type or "random"}, ensure_ascii=False)

            elif data_type == "blood_pressure":
                if systolic is None or diastolic is None:
                    return json.dumps({"error": "血压录入需要 systolic 和 diastolic 参数"}, ensure_ascii=False)
                record = BloodPressure(user_id=user_id, systolic=systolic, diastolic=diastolic, heart_rate=heart_rate, measured_at=datetime.now(), notes=notes)
                db.add(record)
                db.commit()
                warning = ""
                if systolic >= 180 or diastolic >= 120:
                    warning = " 紧急：血压极高，请立即就医！"
                elif systolic >= 140 or diastolic >= 90:
                    warning = " 注意：血压偏高！"
                return json.dumps({"success": True, "message": f"已录入血压 {systolic}/{diastolic} mmHg" + warning, "systolic": systolic, "diastolic": diastolic, "heart_rate": heart_rate}, ensure_ascii=False)

            elif data_type == "weight":
                if value is None:
                    return json.dumps({"error": "体重录入需要 value 参数"}, ensure_ascii=False)
                auto_bmi = bmi
                if not auto_bmi:
                    user_record = db.query(User).filter(User.id == user_id).first()
                    if user_record and user_record.height:
                        height_m = user_record.height / 100
                        auto_bmi = round(value / (height_m ** 2), 2)
                record = Weight(user_id=user_id, value=value, bmi=auto_bmi, measured_at=datetime.now(), notes=notes)
                db.add(record)
                db.commit()
                return json.dumps({"success": True, "message": f"已录入体重 {value} kg" + (f"，BMI: {auto_bmi}" if auto_bmi else ""), "value": value, "bmi": auto_bmi}, ensure_ascii=False)
            else:
                return json.dumps({"error": f"不支持的数据类型: {data_type}"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def calculate_health_metrics(
        metric_type: str,
        weight: Optional[float] = None,
        height: Optional[float] = None,
        avg_glucose: Optional[float] = None,
    ) -> str:
        """
        计算健康指标

        参数:
        - metric_type: 指标类型（bmi-身体质量指数, hba1c_estimate-估算糖化血红蛋白）
        - weight: 体重(kg)，计算BMI时必填
        - height: 身高(cm)，计算BMI时必填
        - avg_glucose: 平均血糖(mmol/L)，估算HbA1c时必填

        返回: 计算结果
        """
        try:
            if metric_type == "bmi":
                if not weight or not height:
                    return json.dumps({"error": "需要体重(kg)和身高(cm)参数"}, ensure_ascii=False)

                height_m = height / 100
                bmi = weight / (height_m ** 2)

                if bmi < 18.5:
                    category = "偏瘦"
                elif bmi < 24:
                    category = "正常"
                elif bmi < 28:
                    category = "超重"
                else:
                    category = "肥胖"

                return json.dumps({
                    "metric": "BMI",
                    "value": round(bmi, 2),
                    "category": category,
                    "interpretation": f"您的BMI为{round(bmi, 2)}，属于{category}范围"
                }, ensure_ascii=False)

            elif metric_type == "hba1c_estimate":

                if not avg_glucose:
                    return json.dumps({"error": "需要平均血糖值"}, ensure_ascii=False)

                hba1c = (avg_glucose + 2.59) / 1.59

                if hba1c < 6.5:
                    category = "控制良好"
                elif hba1c < 7.0:
                    category = "控制尚可"
                elif hba1c < 8.0:
                    category = "需要改善"
                else:
                    category = "控制不佳"

                return json.dumps({
                    "metric": "HbA1c估算",
                    "value": round(hba1c, 2),
                    "unit": "%",
                    "category": category,
                    "note": "这是基于平均血糖的估算值，实际值需要验血检测"
                }, ensure_ascii=False)

            else:
                return json.dumps({"error": "不支持的指标类型"}, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def get_dashboard_summary() -> str:
        """
        获取患者健康仪表盘聚合数据，包括最新指标、趋势、预警数、目标进度

        返回: 仪表盘数据汇总
        """
        try:
            from ...models import BloodGlucose, BloodPressure, Weight, Alert, ExerciseRecord, HealthGoal, FollowUpPlan
            now = datetime.now()
            seven_days = now - timedelta(days=7)

            # 最新血糖
            latest_glucose = db.query(BloodGlucose).filter(
                BloodGlucose.user_id == user_id
            ).order_by(desc(BloodGlucose.measured_at)).first()

            # 最新血压
            latest_bp = db.query(BloodPressure).filter(
                BloodPressure.user_id == user_id
            ).order_by(desc(BloodPressure.measured_at)).first()

            # 最新体重
            latest_weight = db.query(Weight).filter(
                Weight.user_id == user_id
            ).order_by(desc(Weight.measured_at)).first()

            # 未读预警数
            unread_alerts = db.query(Alert).filter(
                and_(Alert.user_id == user_id, Alert.is_read == False)
            ).count()

            # 本周运动时长
            exercises = db.query(ExerciseRecord).filter(
                and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= seven_days)
            ).all()
            weekly_exercise_min = sum(r.duration for r in exercises)

            # 活跃目标数
            active_goals = db.query(HealthGoal).filter(
                and_(HealthGoal.user_id == user_id, HealthGoal.status == "active")
            ).count()

            # 待随访
            upcoming_followup = db.query(FollowUpPlan).filter(
                and_(
                    FollowUpPlan.user_id == user_id,
                    FollowUpPlan.status == "active",
                    FollowUpPlan.next_follow_date <= date.today() + timedelta(days=7),
                )
            ).count()

            dashboard = {
                "latest_glucose": {
                    "value": latest_glucose.value if latest_glucose else None,
                    "time": latest_glucose.measured_at.strftime("%Y-%m-%d %H:%M") if latest_glucose else None,
                },
                "latest_blood_pressure": {
                    "systolic": latest_bp.systolic if latest_bp else None,
                    "diastolic": latest_bp.diastolic if latest_bp else None,
                    "time": latest_bp.measured_at.strftime("%Y-%m-%d %H:%M") if latest_bp else None,
                },
                "latest_weight": {
                    "value": latest_weight.value if latest_weight else None,
                    "bmi": latest_weight.bmi if latest_weight else None,
                    "time": latest_weight.measured_at.strftime("%Y-%m-%d %H:%M") if latest_weight else None,
                },
                "unread_alerts": unread_alerts,
                "weekly_exercise_min": weekly_exercise_min,
                "active_goals": active_goals,
                "upcoming_followups": upcoming_followup,
            }

            return json.dumps(dashboard, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [query_health_data, analyze_health_trend, record_health_data, calculate_health_metrics, get_dashboard_summary]
