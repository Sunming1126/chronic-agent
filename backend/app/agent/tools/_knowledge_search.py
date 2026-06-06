"""知识库缓存与搜索辅助函数"""

import json
import os
import re
from typing import Optional, List, Dict, Any


_knowledge_base_cache: Optional[List[Dict[str, Any]]] = None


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
    对知识库进行模糊关键词搜索，返回评分最高的 top_k 条结果。

    评分逻辑：
    - title 匹配权重 3，keywords 匹配权重 2，content 匹配权重 1，category 匹配权重 2
    """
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
