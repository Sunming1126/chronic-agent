"""知识库工具 - 知识搜索与文章推荐"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def search_knowledge(query: str, category: Optional[str] = None) -> str:
        """
        检索医疗知识库，支持模糊关键词匹配和分类过滤，返回最相关的知识条目。

        参数:
        - query: 查询问题或关键词，例如"糖尿病饮食"、"低血糖怎么处理"、"高血压吃什么药"
        - category: 可选，按分类过滤。可选值：diabetes(糖尿病)、hypertension(高血压)、chd(冠心病)、copd(慢阻肺)、general(通用)。也支持中文分类名。

        返回: 最相关的知识条目（最多3条），包含标题、内容、来源等
        """
        try:
            from ._knowledge_search import _search_knowledge_entries
            results = _search_knowledge_entries(query, category=category, top_k=3)
            if results:
                output = []
                for entry in results:
                    output.append({
                        "id": entry.get("id"),
                        "title": entry.get("title"),
                        "category": entry.get("category"),
                        "content": entry.get("content"),
                        "source": entry.get("source"),
                    })
                return json.dumps(output, ensure_ascii=False)
            else:
                return json.dumps({
                    "message": "未找到相关知识，请尝试其他关键词或调整分类",
                    "available_categories": [
                        "diabetes(糖尿病)", "hypertension(高血压)",
                        "chd(冠心病)", "copd(慢阻肺)", "general(通用/综合)"
                    ],
                    "suggestions": [
                        "糖尿病饮食", "血糖监测", "低血糖", "高血压用药",
                        "DASH饮食", "冠心病", "COPD", "戒烟", "体重管理",
                        "心理健康", "急救", "睡眠"
                    ]
                }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def search_knowledge_articles(keyword: str, disease_type: str = None, limit: int = 5) -> str:
        """搜索知识库文章。支持按关键词和疾病类型筛选。"""
        try:
            from ...models.knowledge_article import KnowledgeArticle
            from sqlalchemy import cast, text
            from sqlalchemy.dialects.postgresql import JSONB
            query = db.query(KnowledgeArticle).filter(KnowledgeArticle.is_published == True)
            if keyword:
                query = query.filter(KnowledgeArticle.title.ilike(f"%{keyword}%"))
            if disease_type:
                # disease_types 是 JSON 列，需要 cast 为 JSONB 才能用 contains
                query = query.filter(cast(KnowledgeArticle.disease_types, JSONB).contains([disease_type]))
            articles = query.order_by(KnowledgeArticle.read_count.desc()).limit(limit).all()
            result = [{"id": a.id, "title": a.title, "summary": a.summary or a.title, "read_count": a.read_count} for a in articles]
            return json.dumps({"articles": result, "total": len(result)}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def recommend_articles(patient_id: int, count: int = 3) -> str:
        """根据患者疾病类型推荐健康知识文章。"""
        try:
            from ...models import User
            from ...models.knowledge_article import KnowledgeArticle
            from sqlalchemy import cast
            from sqlalchemy.dialects.postgresql import JSONB
            user = db.query(User).filter(User.id == patient_id).first()
            disease_type = str(user.disease_type.value) if user and user.disease_type else None
            query = db.query(KnowledgeArticle).filter(KnowledgeArticle.is_published == True)
            if disease_type:
                query = query.filter(cast(KnowledgeArticle.disease_types, JSONB).contains([disease_type]))
            articles = query.order_by(KnowledgeArticle.read_count.desc()).limit(count).all()
            result = [{"id": a.id, "title": a.title, "summary": a.summary, "content_type": a.content_type} for a in articles]
            return json.dumps({"recommendations": result, "disease_type": disease_type}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def get_article_detail(article_id: int) -> str:
        """获取知识库文章详情。"""
        try:
            from ...models.knowledge_article import KnowledgeArticle
            a = db.query(KnowledgeArticle).filter(KnowledgeArticle.id == article_id).first()
            if not a:
                return json.dumps({"error": "文章不存在"}, ensure_ascii=False)
            a.read_count += 1
            db.commit()
            return json.dumps({
                "id": a.id, "title": a.title, "content": (a.content or "")[:500],
                "summary": a.summary, "tags": a.tags, "read_count": a.read_count
            }, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [search_knowledge, search_knowledge_articles, recommend_articles, get_article_detail]
