"""问卷管理API"""

import logging
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func as sa_func
from pydantic import BaseModel
from datetime import datetime

from ..database.base import get_db
from ..core.deps import get_current_user
from ..models.auth import SysUser
from ..models.questionnaire import (
    Questionnaire,
    Question,
    QuestionnaireResponse,
    ResponseAnswer,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/questionnaire", tags=["问卷管理"])


# ---- Pydantic 请求模型 ----

class QuestionnaireCreate(BaseModel):
    title: str
    type: str                                   # followup/satisfaction/screening/assessment
    disease_type: Optional[str] = None          # diabetes/hypertension/both
    description: Optional[str] = None
    scoring_rules: Optional[dict] = None        # {"ranges": [{"min":0,"max":5,"label":"良好"},…]}
    auto_fill_fields: Optional[list] = None     # 从患者档案自动填充的字段列表


class QuestionnaireUpdate(BaseModel):
    title: Optional[str] = None
    type: Optional[str] = None
    disease_type: Optional[str] = None
    description: Optional[str] = None
    scoring_rules: Optional[dict] = None
    skip_logic: Optional[dict] = None
    auto_fill_fields: Optional[list] = None


class QuestionItem(BaseModel):
    id: Optional[int] = None                    # 有 id 则更新，无 id 则新增
    sort_order: int = 0
    question_text: str
    question_type: str                          # single_choice/multiple_choice/text/scale/…
    options: Optional[list] = None              # [{label, value, score}]
    validation_rules: Optional[dict] = None
    conditional_display: Optional[dict] = None
    score_weight: float = 1.0
    is_required: bool = True


class DistributeRequest(BaseModel):
    patient_ids: List[int]


class AnswerItem(BaseModel):
    question_id: int
    answer_value: str


class ResponseSubmit(BaseModel):
    questionnaire_id: int
    patient_id: int
    answers: List[AnswerItem]


# ---- 辅助函数 ----

def _questionnaire_to_dict(q: Questionnaire, include_questions: bool = False) -> dict:
    """问卷转字典"""
    data = {
        "id": q.id,
        "title": q.title,
        "description": q.description,
        "type": q.type,
        "disease_type": q.disease_type,
        "scoring_rules": q.scoring_rules,
        "skip_logic": q.skip_logic,
        "auto_fill_fields": q.auto_fill_fields,
        "status": q.status,
        "total_responses": q.total_responses,
        "created_by": q.created_by,
        "created_at": q.created_at.strftime("%Y-%m-%d %H:%M:%S") if q.created_at else None,
        "updated_at": q.updated_at.strftime("%Y-%m-%d %H:%M:%S") if q.updated_at else None,
    }
    if include_questions:
        data["questions"] = [_question_to_dict(qu) for qu in sorted(q.questions, key=lambda x: x.sort_order)]
    return data


def _question_to_dict(q: Question) -> dict:
    """题目转字典"""
    return {
        "id": q.id,
        "questionnaire_id": q.questionnaire_id,
        "sort_order": q.sort_order,
        "question_text": q.question_text,
        "question_type": q.question_type,
        "options": q.options,
        "validation_rules": q.validation_rules,
        "conditional_display": q.conditional_display,
        "score_weight": q.score_weight,
        "is_required": q.is_required,
        "created_at": q.created_at.strftime("%Y-%m-%d %H:%M:%S") if q.created_at else None,
    }


def _response_to_dict(r: QuestionnaireResponse, include_answers: bool = False) -> dict:
    """作答记录转字典"""
    data = {
        "id": r.id,
        "questionnaire_id": r.questionnaire_id,
        "patient_id": r.patient_id,
        "follow_up_record_id": r.follow_up_record_id,
        "total_score": r.total_score,
        "score_label": r.score_label,
        "status": r.status,
        "submitted_at": r.submitted_at.strftime("%Y-%m-%d %H:%M:%S") if r.submitted_at else None,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
    }
    if include_answers:
        data["answers"] = [_answer_to_dict(a) for a in r.answers]
    return data


def _answer_to_dict(a: ResponseAnswer) -> dict:
    """单题答案转字典"""
    return {
        "id": a.id,
        "response_id": a.response_id,
        "question_id": a.question_id,
        "answer_value": a.answer_value,
        "score": a.score,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
    }


def _calculate_answer_score(question: Question, answer_value: str) -> float:
    """根据题目选项计算单题得分"""
    if not question.options or not isinstance(question.options, list):
        return 0.0
    for option in question.options:
        # 匹配选项的 value 字段
        if str(option.get("value", "")) == str(answer_value):
            return float(option.get("score", 0)) * question.score_weight
    return 0.0


def _get_score_label(total_score: float, scoring_rules: Optional[dict]) -> Optional[str]:
    """根据总分和评分规则确定评分标签"""
    if not scoring_rules or "ranges" not in scoring_rules:
        return None
    for r in scoring_rules.get("ranges", []):
        min_val = r.get("min", 0)
        max_val = r.get("max", float("inf"))
        if min_val <= total_score <= max_val:
            return r.get("label")
    return None


# ---- API 路由 ----

# ===================== 1. 创建问卷 =====================

@router.post("")
def create_questionnaire(
    data: QuestionnaireCreate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """创建问卷"""
    questionnaire = Questionnaire(
        title=data.title,
        type=data.type,
        disease_type=data.disease_type,
        description=data.description,
        scoring_rules=data.scoring_rules,
        auto_fill_fields=data.auto_fill_fields,
        status="draft",
        created_by=current_user.id,
    )
    db.add(questionnaire)
    db.commit()
    db.refresh(questionnaire)
    logger.info(f"用户 {current_user.id} 创建问卷: {questionnaire.id} - {questionnaire.title}")
    return {"success": True, "data": _questionnaire_to_dict(questionnaire)}


# ===================== 2. 问卷列表 =====================

@router.get("")
def list_questionnaires(
    type: Optional[str] = Query(None, description="问卷类型"),
    disease_type: Optional[str] = Query(None, description="病种"),
    status: Optional[str] = Query(None, description="状态: draft/published/archived"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取问卷列表（支持筛选和分页）"""
    query = db.query(Questionnaire).filter(Questionnaire.status != "archived")
    if type:
        query = query.filter(Questionnaire.type == type)
    if disease_type:
        query = query.filter(Questionnaire.disease_type == disease_type)
    if status:
        query = query.filter(Questionnaire.status == status)

    total = query.count()
    items = query.order_by(desc(Questionnaire.created_at)).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "data": [_questionnaire_to_dict(q) for q in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# ===================== 3. 问卷详情（含题目） =====================

@router.get("/{id}")
def get_questionnaire_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取问卷详情，包含所有题目"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")
    return {"data": _questionnaire_to_dict(questionnaire, include_questions=True)}


# ===================== 4. 更新问卷 =====================

@router.put("/{id}")
def update_questionnaire(
    id: int,
    data: QuestionnaireUpdate,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """更新问卷基本信息"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")
    if questionnaire.status == "archived":
        raise HTTPException(status_code=400, detail="已归档的问卷不可编辑")

    update_data = data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(questionnaire, field, value)
    db.commit()
    db.refresh(questionnaire)
    logger.info(f"用户 {current_user.id} 更新问卷: {id}")
    return {"success": True, "data": _questionnaire_to_dict(questionnaire)}


# ===================== 5. 删除问卷（软删除） =====================

@router.delete("/{id}")
def delete_questionnaire(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """删除问卷（软删除，设置为 archived）"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")

    questionnaire.status = "archived"
    db.commit()
    logger.info(f"用户 {current_user.id} 删除（归档）问卷: {id}")
    return {"success": True, "message": "问卷已归档"}


# ===================== 6. 批量添加/更新题目 =====================

@router.post("/{id}/questions")
def batch_upsert_questions(
    id: int,
    questions: List[QuestionItem],
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """批量添加或更新问卷题目"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")
    if questionnaire.status == "archived":
        raise HTTPException(status_code=400, detail="已归档的问卷不可编辑")

    result_ids = []
    for item in questions:
        if item.id:
            # 更新已有题目
            question = db.query(Question).filter(
                Question.id == item.id,
                Question.questionnaire_id == id,
            ).first()
            if not question:
                raise HTTPException(status_code=404, detail=f"题目 {item.id} 不存在或不属于该问卷")
            question.sort_order = item.sort_order
            question.question_text = item.question_text
            question.question_type = item.question_type
            question.options = item.options
            question.validation_rules = item.validation_rules
            question.conditional_display = item.conditional_display
            question.score_weight = item.score_weight
            question.is_required = item.is_required
            result_ids.append(question.id)
        else:
            # 新增题目
            question = Question(
                questionnaire_id=id,
                sort_order=item.sort_order,
                question_text=item.question_text,
                question_type=item.question_type,
                options=item.options,
                validation_rules=item.validation_rules,
                conditional_display=item.conditional_display,
                score_weight=item.score_weight,
                is_required=item.is_required,
            )
            db.add(question)
            db.flush()  # 获取自动生成的 id
            result_ids.append(question.id)

    db.commit()
    logger.info(f"用户 {current_user.id} 批量更新问卷 {id} 的题目，共 {len(questions)} 题")

    # 重新查询返回最新题目列表
    updated_questions = (
        db.query(Question)
        .filter(Question.questionnaire_id == id)
        .order_by(Question.sort_order)
        .all()
    )
    return {
        "success": True,
        "data": [_question_to_dict(q) for q in updated_questions],
        "affected_ids": result_ids,
    }


# ===================== 7. 发布问卷 =====================

@router.post("/{id}/publish")
def publish_questionnaire(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """发布问卷（draft -> published）"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")
    if questionnaire.status == "published":
        raise HTTPException(status_code=400, detail="问卷已发布，无需重复操作")
    if questionnaire.status == "archived":
        raise HTTPException(status_code=400, detail="已归档的问卷不可发布")

    # 检查是否有题目
    question_count = db.query(Question).filter(Question.questionnaire_id == id).count()
    if question_count == 0:
        raise HTTPException(status_code=400, detail="问卷至少需要一个题目才能发布")

    questionnaire.status = "published"
    db.commit()
    logger.info(f"用户 {current_user.id} 发布问卷: {id}")
    return {"success": True, "message": "问卷已发布", "data": _questionnaire_to_dict(questionnaire)}


# ===================== 8. 分发给患者 =====================

@router.post("/{id}/distribute")
def distribute_questionnaire(
    id: int,
    data: DistributeRequest,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """分发问卷给指定患者列表，为每位患者创建空白作答记录"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")
    if questionnaire.status != "published":
        raise HTTPException(status_code=400, detail="只有已发布的问卷才能分发")

    created_responses = []
    for patient_id in data.patient_ids:
        response = QuestionnaireResponse(
            questionnaire_id=id,
            patient_id=patient_id,
            status="in_progress",
            total_score=None,
            score_label=None,
        )
        db.add(response)
        db.flush()
        created_responses.append(response.id)

    db.commit()
    logger.info(f"用户 {current_user.id} 分发问卷 {id} 给 {len(data.patient_ids)} 名患者")
    return {
        "success": True,
        "message": f"已分发给 {len(data.patient_ids)} 名患者",
        "response_ids": created_responses,
    }


# ===================== 9. 提交作答（自动评分） =====================

@router.post("/response")
def submit_response(
    data: ResponseSubmit,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """提交问卷作答，自动计算得分"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == data.questionnaire_id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")

    # 查找是否有已分发的空白作答记录（in_progress）
    response = (
        db.query(QuestionnaireResponse)
        .filter(
            QuestionnaireResponse.questionnaire_id == data.questionnaire_id,
            QuestionnaireResponse.patient_id == data.patient_id,
            QuestionnaireResponse.status == "in_progress",
        )
        .first()
    )
    if not response:
        # 没有预分发的记录，直接创建新记录
        response = QuestionnaireResponse(
            questionnaire_id=data.questionnaire_id,
            patient_id=data.patient_id,
            status="in_progress",
        )
        db.add(response)
        db.flush()

    # 构建题目映射，用于评分
    questions_map = {}
    for q in questionnaire.questions:
        questions_map[q.id] = q

    # 逐题保存答案并计算得分
    total_score = 0.0
    for ans in data.answers:
        question = questions_map.get(ans.question_id)
        if not question:
            logger.warning(f"提交作答时题目 {ans.question_id} 不存在于问卷 {data.questionnaire_id}")
            continue

        answer_score = _calculate_answer_score(question, ans.answer_value)
        total_score += answer_score

        answer = ResponseAnswer(
            response_id=response.id,
            question_id=ans.question_id,
            answer_value=ans.answer_value,
            score=answer_score,
        )
        db.add(answer)

    # 更新作答记录的总分和标签
    response.total_score = round(total_score, 2)
    response.score_label = _get_score_label(total_score, questionnaire.scoring_rules)
    response.status = "completed"
    response.submitted_at = datetime.now()

    # 更新问卷的作答总数
    questionnaire.total_responses = (questionnaire.total_responses or 0) + 1

    db.commit()
    db.refresh(response)
    logger.info(
        f"患者 {data.patient_id} 提交问卷 {data.questionnaire_id} 作答，"
        f"得分: {response.total_score}，标签: {response.score_label}"
    )
    return {"success": True, "data": _response_to_dict(response, include_answers=True)}


# ===================== 10. 获取单条作答详情 =====================

@router.get("/response/{response_id}")
def get_response_detail(
    response_id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取单条作答记录详情（含各题答案）"""
    response = db.query(QuestionnaireResponse).filter(QuestionnaireResponse.id == response_id).first()
    if not response:
        raise HTTPException(status_code=404, detail="作答记录不存在")
    return {"data": _response_to_dict(response, include_answers=True)}


# ===================== 11. 问卷的所有作答列表 =====================

@router.get("/{id}/responses")
def list_questionnaire_responses(
    id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """获取指定问卷的所有作答记录（分页）"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")

    query = db.query(QuestionnaireResponse).filter(QuestionnaireResponse.questionnaire_id == id)
    total = query.count()
    items = (
        query.order_by(desc(QuestionnaireResponse.submitted_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [_response_to_dict(r) for r in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# ===================== 12. 问卷统计分析 =====================

@router.get("/analytics/{id}")
def get_questionnaire_analytics(
    id: int,
    db: Session = Depends(get_db),
    current_user: SysUser = Depends(get_current_user),
):
    """问卷统计分析：作答数、平均分、分数分布、各题统计"""
    questionnaire = db.query(Questionnaire).filter(Questionnaire.id == id).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="问卷不存在")

    # 已完成的作答记录
    completed_responses = (
        db.query(QuestionnaireResponse)
        .filter(
            QuestionnaireResponse.questionnaire_id == id,
            QuestionnaireResponse.status == "completed",
        )
        .all()
    )

    response_count = len(completed_responses)

    # 平均分
    scores = [r.total_score for r in completed_responses if r.total_score is not None]
    avg_score = round(sum(scores) / len(scores), 2) if scores else 0
    max_score = max(scores) if scores else 0
    min_score = min(scores) if scores else 0

    # 分数分布（按评分标签分组）
    score_distribution = {}
    for r in completed_responses:
        label = r.score_label or "未分类"
        score_distribution[label] = score_distribution.get(label, 0) + 1

    # 各题统计
    question_stats = []
    for question in sorted(questionnaire.questions, key=lambda x: x.sort_order):
        # 查询该题的所有答案
        answers = (
            db.query(ResponseAnswer)
            .filter(
                ResponseAnswer.question_id == question.id,
                ResponseAnswer.response_id.in_([r.id for r in completed_responses]),
            )
            .all()
        ) if completed_responses else []

        stat = {
            "question_id": question.id,
            "question_text": question.question_text,
            "question_type": question.question_type,
            "answer_count": len(answers),
        }

        if question.question_type in ("single_choice", "multiple_choice") and question.options:
            # 选择题：统计各选项选择次数
            option_counts = {}
            for opt in question.options:
                option_counts[str(opt.get("value", ""))] = {
                    "label": opt.get("label", ""),
                    "count": 0,
                }
            for a in answers:
                val = str(a.answer_value) if a.answer_value else ""
                # multiple_choice 可能是逗号分隔的多个值
                if question.question_type == "multiple_choice":
                    for v in val.split(","):
                        v = v.strip()
                        if v in option_counts:
                            option_counts[v]["count"] += 1
                else:
                    if val in option_counts:
                        option_counts[val]["count"] += 1
            stat["option_distribution"] = option_counts
        elif question.question_type in ("scale", "number", "blood_glucose", "blood_pressure"):
            # 数值类题：计算平均值
            numeric_values = []
            for a in answers:
                try:
                    numeric_values.append(float(a.answer_value))
                except (ValueError, TypeError):
                    pass
            if numeric_values:
                stat["avg_value"] = round(sum(numeric_values) / len(numeric_values), 2)
                stat["max_value"] = max(numeric_values)
                stat["min_value"] = min(numeric_values)

        # 该题的平均得分
        answer_scores = [a.score for a in answers if a.score is not None]
        stat["avg_score"] = round(sum(answer_scores) / len(answer_scores), 2) if answer_scores else 0

        question_stats.append(stat)

    return {
        "data": {
            "questionnaire_id": id,
            "questionnaire_title": questionnaire.title,
            "response_count": response_count,
            "avg_score": avg_score,
            "max_score": max_score,
            "min_score": min_score,
            "score_distribution": score_distribution,
            "question_stats": question_stats,
        }
    }
