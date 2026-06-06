"""问卷系统模型"""

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..database.base import Base


class Questionnaire(Base):
    """问卷"""
    __tablename__ = "questionnaires"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(String(30), nullable=False)                # followup/satisfaction/screening/assessment
    disease_type = Column(String(30), nullable=True)         # diabetes/hypertension/both
    scoring_rules = Column(JSON, nullable=True)              # 评分配置
    skip_logic = Column(JSON, nullable=True)                 # 条件跳题规则
    auto_fill_fields = Column(JSON, nullable=True)           # 从患者档案自动填充的字段
    status = Column(String(20), default="draft")             # draft/published/archived
    total_responses = Column(Integer, default=0)
    created_by = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    questions = relationship("Question", back_populates="questionnaire",
                             cascade="all, delete-orphan", lazy="selectin")
    responses = relationship("QuestionnaireResponse", back_populates="questionnaire",
                             lazy="selectin")

    def __repr__(self):
        return f"<Questionnaire(id={self.id}, title={self.title})>"


class Question(Base):
    """问卷题目"""
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_id = Column(Integer, ForeignKey("questionnaires.id"), nullable=False)
    sort_order = Column(Integer, default=0)
    question_text = Column(Text, nullable=False)
    question_type = Column(String(30), nullable=False)       # single_choice/multiple_choice/text/scale/date/blood_pressure/blood_glucose/number
    options = Column(JSON, nullable=True)                    # [{label, value, score}]
    validation_rules = Column(JSON, nullable=True)           # {required, min, max, pattern}
    conditional_display = Column(JSON, nullable=True)        # 条件显示（依赖其他题目的答案）
    score_weight = Column(Float, default=1.0)
    is_required = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())

    questionnaire = relationship("Questionnaire", back_populates="questions")

    def __repr__(self):
        return f"<Question(id={self.id}, type={self.question_type})>"


class QuestionnaireResponse(Base):
    """问卷作答记录"""
    __tablename__ = "questionnaire_responses"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_id = Column(Integer, ForeignKey("questionnaires.id"), nullable=False)
    patient_id = Column(Integer, nullable=False)
    follow_up_record_id = Column(Integer, nullable=True)
    total_score = Column(Float, nullable=True)
    score_label = Column(String(50), nullable=True)          # e.g. "良好", "需关注"
    status = Column(String(20), default="completed")         # in_progress/completed
    submitted_at = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

    questionnaire = relationship("Questionnaire", back_populates="responses")
    answers = relationship("ResponseAnswer", back_populates="response",
                           cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self):
        return f"<QuestionnaireResponse(id={self.id}, questionnaire_id={self.questionnaire_id})>"


class ResponseAnswer(Base):
    """单题作答"""
    __tablename__ = "response_answers"

    id = Column(Integer, primary_key=True, index=True)
    response_id = Column(Integer, ForeignKey("questionnaire_responses.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    answer_value = Column(Text, nullable=True)               # 答案文本/选项值
    score = Column(Float, default=0)
    created_at = Column(DateTime, default=func.now())

    response = relationship("QuestionnaireResponse", back_populates="answers")

    def __repr__(self):
        return f"<ResponseAnswer(id={self.id}, question_id={self.question_id})>"
