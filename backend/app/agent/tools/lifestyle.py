"""生活方式工具 - 饮食记录、运动记录与分析"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def log_diet(
        meal_type: str,
        food_items: str,
        meal_time: Optional[str] = None,
    ) -> str:
        """
        记录饮食，AI自动估算营养成分

        参数:
        - meal_type: 餐次类型（breakfast-早餐, lunch-午餐, dinner-晚餐, snack-加餐）
        - food_items: 食物列表JSON字符串，如'[{"name":"米饭","amount":"150g","calories":174}]'
        - meal_time: 用餐时间（可选，默认当前时间）

        返回: 记录结果
        """
        try:
            from ...models import DietRecord

            items = json.loads(food_items) if isinstance(food_items, str) else food_items

            total_cal = sum(item.get("calories", 0) for item in items)
            total_carbs = sum(item.get("carbs", 0) for item in items)
            total_protein = sum(item.get("protein", 0) for item in items)
            total_fat = sum(item.get("fat", 0) for item in items)
            total_sodium = sum(item.get("sodium", 0) for item in items)

            mt = None
            if meal_time:
                try:
                    mt = datetime.strptime(meal_time, "%Y-%m-%d %H:%M")
                except:
                    mt = datetime.now()
            else:
                mt = datetime.now()

            record = DietRecord(
                user_id=user_id,
                meal_type=meal_type,
                food_items=items,
                total_calories=total_cal,
                total_carbs=total_carbs,
                total_protein=total_protein,
                total_fat=total_fat,
                total_sodium=total_sodium,
                meal_time=mt,
            )
            db.add(record)
            db.commit()

            meal_names = {"breakfast": "早餐", "lunch": "午餐", "dinner": "晚餐", "snack": "加餐"}
            return json.dumps({
                "success": True,
                "message": f"已记录{meal_names.get(meal_type, meal_type)}",
                "food_count": len(items),
                "total_calories": total_cal,
                "foods": [item.get("name", "") for item in items],
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def analyze_diet(days: int = 7) -> str:
        """
        分析近期饮食结构，给出改善建议

        参数:
        - days: 分析最近多少天，默认7天

        返回: 饮食分析结果
        """
        try:
            from ...models import DietRecord

            start_date = datetime.now() - timedelta(days=days)
            records = db.query(DietRecord).filter(
                and_(DietRecord.user_id == user_id, DietRecord.meal_time >= start_date)
            ).all()

            if not records:
                return json.dumps({"message": f"最近{days}天没有饮食记录"}, ensure_ascii=False)

            total_cal = sum(r.total_calories or 0 for r in records)
            total_carbs = sum(r.total_carbs or 0 for r in records)
            total_protein = sum(r.total_protein or 0 for r in records)
            total_fat = sum(r.total_fat or 0 for r in records)
            total_sodium = sum(r.total_sodium or 0 for r in records)

            avg_daily_cal = round(total_cal / days, 1)

            suggestions = []
            if avg_daily_cal > 2000:
                suggestions.append("日均热量偏高，建议控制在1500-1800千卡")
            if total_sodium / days > 2300:
                suggestions.append("钠摄入偏高，注意减少盐分摄入")
            if total_carbs / days > 300:
                suggestions.append("碳水化合物偏高，建议减少精制主食")

            if not suggestions:
                suggestions.append("饮食结构整体合理，请继续保持")

            return json.dumps({
                "period_days": days,
                "total_meals": len(records),
                "avg_daily_calories": avg_daily_cal,
                "avg_daily_carbs": round(total_carbs / days, 1),
                "avg_daily_protein": round(total_protein / days, 1),
                "avg_daily_fat": round(total_fat / days, 1),
                "avg_daily_sodium": round(total_sodium / days, 1),
                "suggestions": suggestions,
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def log_exercise(
        exercise_type: str,
        duration: int,
        intensity: str = "medium",
        blood_glucose_before: Optional[float] = None,
        blood_glucose_after: Optional[float] = None,
    ) -> str:
        """
        记录运动

        参数:
        - exercise_type: 运动类型（walking-快走, jogging-慢跑, swimming-游泳, cycling-骑车, tai_chi-太极, yoga-瑜伽, other-其他）
        - duration: 时长（分钟）
        - intensity: 强度（low-低, medium-中, high-高）
        - blood_glucose_before: 运动前血糖（可选）
        - blood_glucose_after: 运动后血糖（可选）

        返回: 记录结果
        """
        try:
            from ...models import ExerciseRecord

            cal_rates = {
                "walking": 4.0, "jogging": 8.0, "swimming": 7.0,
                "cycling": 6.0, "tai_chi": 3.5, "yoga": 3.0, "other": 5.0,
            }
            rate = cal_rates.get(exercise_type, 5.0)
            multiplier = {"low": 0.8, "medium": 1.0, "high": 1.3}.get(intensity, 1.0)
            calories = round(rate * duration * multiplier, 1)

            record = ExerciseRecord(
                user_id=user_id,
                exercise_type=exercise_type,
                duration=duration,
                intensity=intensity,
                calories_burned=calories,
                blood_glucose_before=blood_glucose_before,
                blood_glucose_after=blood_glucose_after,
                exercise_time=datetime.now(),
            )
            db.add(record)
            db.commit()

            type_names = {
                "walking": "快走", "jogging": "慢跑", "swimming": "游泳",
                "cycling": "骑车", "tai_chi": "太极", "yoga": "瑜伽", "other": "其他",
            }

            result = {
                "success": True,
                "message": f"已记录{type_names.get(exercise_type, exercise_type)}{duration}分钟",
                "calories_burned": calories,
            }

            if blood_glucose_before and blood_glucose_after:
                change = round(blood_glucose_after - blood_glucose_before, 2)
                result["glucose_change"] = change
                result["glucose_note"] = f"运动后血糖{'下降' if change < 0 else '上升'}{abs(change)} mmol/L"

            return json.dumps(result, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def analyze_exercise_impact(days: int = 7) -> str:
        """
        分析运动对血糖/血压的影响

        参数:
        - days: 分析最近多少天，默认7天

        返回: 运动影响分析
        """
        try:
            from ...models import ExerciseRecord

            start_date = datetime.now() - timedelta(days=days)
            records = db.query(ExerciseRecord).filter(
                and_(ExerciseRecord.user_id == user_id, ExerciseRecord.exercise_time >= start_date)
            ).all()

            if not records:
                return json.dumps({"message": f"最近{days}天没有运动记录"}, ensure_ascii=False)

            total_duration = sum(r.duration for r in records)
            total_calories = sum(r.calories_burned or 0 for r in records)
            weekly_target = 150

            glucose_impacts = []
            for r in records:
                if r.blood_glucose_before and r.blood_glucose_after:
                    glucose_impacts.append(r.blood_glucose_after - r.blood_glucose_before)

            avg_glucose_change = round(sum(glucose_impacts) / len(glucose_impacts), 2) if glucose_impacts else None

            return json.dumps({
                "period_days": days,
                "total_sessions": len(records),
                "total_duration": total_duration,
                "total_calories": round(total_calories, 1),
                "weekly_target": weekly_target,
                "progress_pct": round(total_duration / weekly_target * 100, 1) if days >= 7 else None,
                "avg_glucose_change": avg_glucose_change,
                "analysis": f"最近{days}天运动{len(records)}次，共{total_duration}分钟，消耗{round(total_calories,1)}千卡。"
                           + (f"运动后血糖平均变化{avg_glucose_change} mmol/L。" if avg_glucose_change else "")
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [log_diet, analyze_diet, log_exercise, analyze_exercise_impact]
