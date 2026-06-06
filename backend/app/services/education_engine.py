"""个性化宣教引擎 - 根据患者病种 + 近期数据趋势推送宣教"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from ..database.base import SessionLocal
from ..models.intervention import HealthEducation
from ..models.notification import Notification
from .ws_manager import ws_manager


# 病种 → 宣教知识库
EDUCATION_CONTENT = {
    "糖尿病": [
        {"title": "低GI饮食指南", "content": "选择全谷物、豆类等低GI食物，避免精制碳水化合物。建议主食选择糙米、燕麦，搭配蔬菜和优质蛋白。", "category": "diet"},
        {"title": "运动降糖秘籍", "content": "餐后30分钟开始中等强度运动（快走、游泳），持续30-45分钟，有助于降低餐后血糖。运动前后注意监测血糖。", "category": "exercise"},
        {"title": "血糖监测要点", "content": "空腹血糖在4.4-7.0mmol/L为达标，餐后2h血糖<10.0mmol/L。建议每周至少监测3-4次，并记录饮食和运动情况。", "category": "monitoring"},
        {"title": "糖尿病足护理", "content": "每天检查双脚，保持清洁干燥。选择合适的鞋袜，避免赤脚行走。发现破损或溃疡及时就医。", "category": "care"},
        {"title": "低血糖应急处理", "content": "出现心慌、出汗、手抖等低血糖症状时，立即进食15g速效碳水（2-3块糖果），15分钟后复测血糖。", "category": "emergency"},
    ],
    "高血压": [
        {"title": "DASH饮食法", "content": "多吃蔬菜水果、全谷物、低脂乳制品，减少红肉和甜食。每日钠摄入<2300mg（约6g盐），高血压患者建议<1500mg。", "category": "diet"},
        {"title": "低钠饮食指南", "content": "避免腌制食品、方便面、酱油等高钠食物。做菜时用低钠盐，出锅前放盐减少用量。多用醋、柠檬汁、香料调味。", "category": "diet"},
        {"title": "血压正确测量", "content": "测量前静坐5分钟，手臂放桌上与心脏同高。每天固定时间测量2次（晨起和睡前），连续7天取均值。", "category": "monitoring"},
        {"title": "高血压运动处方", "content": "建议每周5天、每次30分钟的中等强度有氧运动（快走、骑车、游泳）。避免突然剧烈运动和憋气用力。", "category": "exercise"},
        {"title": "情绪管理与血压", "content": "长期焦虑和压力会升高血压。建议学习腹式呼吸、冥想等放松技巧。保持规律作息，每天睡眠7-8小时。", "category": "lifestyle"},
    ],
}


class EducationEngine:
    """个性化宣教引擎"""

    async def push_for_user(self, user_id: int) -> dict:
        """为指定用户推送宣教内容"""
        db = SessionLocal()
        try:
            # 获取用户病种
            from ..models import User
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return {"pushed": False, "reason": "user_not_found"}

            disease_type_raw = str(user.disease_type.value) if user.disease_type else ""
            # 映射英文 enum 到中文
            disease_map = {"diabetes": "糖尿病", "hypertension": "高血压", "both": "糖尿病,高血压"}
            disease_type = disease_map.get(disease_type_raw, disease_type_raw)

            # 获取适用的宣教内容
            contents = []
            for key, items in EDUCATION_CONTENT.items():
                if key in disease_type:
                    contents.extend(items)

            if not contents:
                # 默认推送通用内容
                contents = EDUCATION_CONTENT.get("糖尿病", [])[:2] + EDUCATION_CONTENT.get("高血压", [])[:2]

            # 检查7天内已推送的内容，避免重复
            week_ago = datetime.now() - timedelta(days=7)
            recent_titles = db.query(Notification.title).filter(
                and_(
                    Notification.user_id == user_id,
                    Notification.category == "education",
                    Notification.created_at >= week_ago,
                )
            ).all()
            recent_titles = {t[0] for t in recent_titles}

            # 选择未推送的内容
            to_push = None
            for content in contents:
                if content["title"] not in recent_titles:
                    to_push = content
                    break

            if not to_push:
                return {"pushed": False, "reason": "all_recently_pushed"}

            # 创建宣教推送
            notification = Notification(
                user_id=user_id,
                category="education",
                title=to_push["title"],
                message=to_push["content"],
                urgency="low",
                source="system",
                action={"type": "navigate", "path": "/health-education"},
            )
            db.add(notification)
            db.commit()

            # WS 推送
            await ws_manager.send_event(user_id, "notification", notification.to_dict())

            # 同时发送主动消息到 Chat
            await ws_manager.send_event(user_id, "proactive_message", {
                "content": f"健康知识分享：**{to_push['title']}**\n\n{to_push['content']}",
                "source": "education",
            })

            return {"pushed": True, "title": to_push["title"]}

        except Exception as e:
            print(f"[EducationEngine] error: {e}")
            db.rollback()
            return {"pushed": False, "error": str(e)}
        finally:
            db.close()


# 全局单例
education_engine = EducationEngine()
