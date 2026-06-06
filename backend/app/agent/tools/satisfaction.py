"""满意度调查工具"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def create_satisfaction_survey(
        name: str,
        questionnaire_id: int = None,
        channel: str = "app",
    ) -> str:
        """创建满意度调查。channel: app/sms/wechat。"""
        try:
            from ...models.satisfaction_survey import SatisfactionSurvey
            survey = SatisfactionSurvey(name=name, questionnaire_id=questionnaire_id, channel=channel)
            db.add(survey)
            db.commit()
            return json.dumps({"success": True, "id": survey.id, "message": f"满意度调查「{name}」已创建"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def get_survey_results(survey_id: int = None) -> str:
        """获取满意度调查结果。不指定survey_id则返回所有调查的汇总。"""
        try:
            from ...models.satisfaction_survey import SatisfactionSurvey
            if survey_id:
                s = db.query(SatisfactionSurvey).filter(SatisfactionSurvey.id == survey_id).first()
                if not s:
                    return json.dumps({"error": "调查不存在"}, ensure_ascii=False)
                rate = round(s.total_responded / s.total_sent * 100, 1) if s.total_sent > 0 else 0
                return json.dumps({"name": s.name, "total_sent": s.total_sent, "total_responded": s.total_responded, "response_rate": rate, "avg_score": s.avg_score}, ensure_ascii=False)
            surveys = db.query(SatisfactionSurvey).all()
            total_sent = sum(s.total_sent for s in surveys)
            total_responded = sum(s.total_responded for s in surveys)
            avg_rate = round(total_responded / total_sent * 100, 1) if total_sent > 0 else 0
            scores = [s.avg_score for s in surveys if s.avg_score]
            avg_score = round(sum(scores) / len(scores), 1) if scores else 0
            return json.dumps({"total_surveys": len(surveys), "total_sent": total_sent, "avg_response_rate": avg_rate, "avg_score": avg_score}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [create_satisfaction_survey, get_survey_results]
