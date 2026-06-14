"""知识库缓存与搜索辅助函数 — RAG + 传统关键词双引擎"""

import json
import os
import re
import logging
from typing import Optional, List, Dict, Any


logger = logging.getLogger("knowledge_search")

_knowledge_base_cache: Optional[List[Dict[str, Any]]] = None

# ── RAG 全局单例（懒加载）──
_rag_retriever = None


def _get_rag_retriever():
    """获取 RAG 混合检索器（ChromaDB + BM25），未索引时返回 None"""
    global _rag_retriever
    if _rag_retriever is not None:
        return _rag_retriever if _rag_retriever is not False else None

    try:
        from app.knowledge.rag.retriever import HybridRetriever
        retriever = HybridRetriever()
        if retriever.is_indexed():
            _rag_retriever = retriever
            logger.info("[KnowSearch] RAG 引擎已加载 (chunks=%d)", retriever.chunk_count())
            return retriever
        else:
            _rag_retriever = False
            logger.info("[KnowSearch] ChromaDB 未索引，使用传统关键词引擎")
            return None
    except Exception as e:
        _rag_retriever = False
        logger.warning("[KnowSearch] RAG 引擎加载失败: %s", e)
        return None


def _load_knowledge_base() -> List[Dict[str, Any]]:
    """加载知识库JSON文件，使用模块级缓存避免重复IO"""
    global _knowledge_base_cache
    if _knowledge_base_cache is not None:
        return _knowledge_base_cache

    possible_paths = [
        os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "knowledge", "chronic_disease.json"),
        os.path.join(os.path.dirname(__file__), "..", "..", "knowledge", "chronic_disease.json"),
        os.path.join(os.path.dirname(__file__), "..", "..", "..", "knowledge", "chronic_disease.json"),
    ]

    for path in possible_paths:
        abs_path = os.path.abspath(path)
        if os.path.exists(abs_path):
            with open(abs_path, "r", encoding="utf-8") as f:
                _knowledge_base_cache = json.load(f)
                return _knowledge_base_cache

    _knowledge_base_cache = []
    return _knowledge_base_cache


def _search_knowledge_entries(
    query: str,
    category: Optional[str] = None,
    top_k: int = 3,
) -> List[Dict[str, Any]]:
    """
    混合知识检索（自动选择引擎）：
    1. ChromaDB + BM25 RAG 已索引 → 使用 RAG（向量 0.6 + BM25 0.4）
    2. RAG 未索引 → 回退到传统关键词评分
    """
    # ── 尝试 RAG 引擎 ──
    rag = _get_rag_retriever()
    if rag is not None:
        try:
            rag_results = rag.search(query, top_k=top_k)
            if rag_results:
                logger.info("[KnowSearch] RAG hits=%d for query='%s'", len(rag_results), query[:30])
                return rag_results
        except Exception as e:
            logger.warning("[KnowSearch] RAG search failed: %s, fallback", e)

    # ── 传统关键词引擎（兜底）──
    entries = _load_knowledge_base()
    if not entries:
        return []

    if category:
        category_lower = category.lower()
        category_map = {
            "糖尿病": "diabetes",
            "高血压": "hypertension",
            "冠心病": "chd",
            "慢阻肺": "copd",
            "通用": "general",
            "综合": "general",
        }
        mapped = category_map.get(category, category_lower)
        entries = [e for e in entries if e.get("category", "").lower() == mapped]

    raw_keywords = re.split(r'[\s,，、。；;：:？?！!]+', query)
    stop_words = {"的", "了", "吗", "呢", "啊", "吧", "是", "在", "和", "与", "或", "有", "我", "你", "他", "她", "它", "这", "那", "什么", "怎么", "如何", "哪些", "请", "帮", "想", "要", "能", "可以", "应该", "需要", "关于"}
    keywords = [kw for kw in raw_keywords if kw and kw not in stop_words]

    if not keywords:
        keywords = [query.strip()] if query.strip() else []

    if not keywords:
        return entries[:top_k] if entries else []

    scored_entries = []
    for entry in entries:
        score = 0
        title = entry.get("title", "")
        content = entry.get("content", "")
        entry_keywords = entry.get("keywords", [])
        entry_category = entry.get("category", "")

        for kw in keywords:
            if kw in title or title in kw:
                score += 3
            for ek in entry_keywords:
                if kw in ek or ek in kw:
                    score += 2
                    break
            if kw in content:
                score += 1
            if kw.lower() == entry_category.lower() or kw in entry_category:
                score += 2

        if score > 0:
            scored_entries.append((score, entry))

    scored_entries.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored_entries[:top_k]]
