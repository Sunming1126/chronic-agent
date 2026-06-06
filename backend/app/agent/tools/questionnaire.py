"""问卷管理工具 - 创建、查询、分发、统计问卷"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def create_questionnaire(
        title: str,
        type: str,
        disease_type: str = None,
        description: str = None,
    ) -> str:
        """创建新问卷。type可选: followup(随访)/satisfaction(满意度)/screening(筛查)/assessment(评估)。"""
        try:
            from ...models.questionnaire import Questionnaire
            q = Questionnaire(title=title, type=type, disease_type=disease_type, description=description)
            db.add(q)
            db.commit()
            return json.dumps({"success": True, "id": q.id, "message": f"问卷「{title}」创建成功"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def list_questionnaires(
        type: str = None,
        status: str = None,
        page: int = 1,
    ) -> str:
        """查询问卷列表。可按类型(followup/satisfaction/screening/assessment)和状态(draft/published/archived)筛选。"""
        try:
            from ...models.questionnaire import Questionnaire
            query = db.query(Questionnaire)
            if type:
                query = query.filter(Questionnaire.type == type)
            if status:
                query = query.filter(Questionnaire.status == status)
            items = query.order_by(Questionnaire.created_at.desc()).offset((page - 1) * 10).limit(10).all()
            result = [{"id": q.id, "title": q.title, "type": q.type, "status": q.status, "responses": q.total_responses} for q in items]
            return json.dumps({"items": result, "total": query.count()}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def distribute_questionnaire(
        questionnaire_id: int,
        patient_ids: str,
    ) -> str:
        """将问卷分发给指定患者。patient_ids为逗号分隔的患者ID列表。"""
        try:
            from ...models.questionnaire import Questionnaire, QuestionnaireResponse
            q = db.query(Questionnaire).filter(Questionnaire.id == questionnaire_id).first()
            if not q:
                return json.dumps({"error": "问卷不存在"}, ensure_ascii=False)
            ids = [int(x.strip()) for x in patient_ids.split(",") if x.strip()]
            count = 0
            for pid in ids:
                resp = QuestionnaireResponse(questionnaire_id=questionnaire_id, patient_id=pid, status="in_progress")
                db.add(resp)
                count += 1
            db.commit()
            return json.dumps({"success": True, "distributed": count, "message": f"问卷已分发给{count}位患者"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def get_questionnaire_results(questionnaire_id: int) -> str:
        """获取问卷的统计结果，包括回收数量、平均分、分数分布。"""
        try:
            from ...models.questionnaire import QuestionnaireResponse
            responses = db.query(QuestionnaireResponse).filter(
                QuestionnaireResponse.questionnaire_id == questionnaire_id,
                QuestionnaireResponse.status == "completed"
            ).all()
            if not responses:
                return json.dumps({"total": 0, "message": "暂无已完成的答卷"}, ensure_ascii=False)
            scores = [r.total_score for r in responses if r.total_score is not None]
            avg_score = round(sum(scores) / len(scores), 1) if scores else 0
            return json.dumps({
                "total_responses": len(responses),
                "avg_score": avg_score,
                "max_score": max(scores) if scores else 0,
                "min_score": min(scores) if scores else 0,
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [create_questionnaire, list_questionnaires, distribute_questionnaire, get_questionnaire_results]
