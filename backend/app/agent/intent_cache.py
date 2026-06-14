"""意图路由缓存 — 对相似输入复用分类结果，降低 LLM 调用次数"""

import hashlib
import time
import logging
from collections import OrderedDict
from typing import Optional, List

logger = logging.getLogger("intent_cache")

# 最大缓存条目
MAX_CACHE_SIZE = 200
# 缓存有效期（秒），到期后自动失效
CACHE_TTL = 300  # 5 分钟


class IntentCache:
    """LRU 意图缓存

    缓存 key: (normalized_message, role) 的 hash
    缓存 value: {groups, confidence, fallback, cached_at}

    normalize 会去掉标点和多余空格，让「查血糖」和「查一下血糖」命中同一缓存。
    """

    def __init__(self):
        self._store: OrderedDict = OrderedDict()
        self._hits = 0
        self._misses = 0

    def _normalize(self, message: str) -> str:
        """归一化消息：去标点、去多余空格，保留核心语义"""
        import re
        # 去掉常见语气词和标点
        msg = re.sub(r"[，。！？、,\.!\?~～的了吧呢吗啊呀哦哈嘿]", "", message)
        # 合并多余空格
        msg = re.sub(r"\s+", "", msg)
        return msg.strip()

    def _make_key(self, message: str, role: str = "") -> str:
        """生成缓存 key"""
        raw = f"{self._normalize(message)}|{role or ''}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    def get(self, message: str, role: str = "") -> Optional[dict]:
        """查询缓存，命中返回 {groups, confidence, fallback}，否则返回 None"""
        key = self._make_key(message, role)
        if key in self._store:
            entry = self._store[key]
            if time.time() - entry["cached_at"] < CACHE_TTL:
                # LRU: 移到末尾
                self._store.move_to_end(key)
                self._hits += 1
                logger.debug(
                    "[IntentCache] HIT key=%s groups=%s (hits=%d misses=%d hit_rate=%.0f%%)",
                    key[:8], entry["groups"], self._hits, self._misses,
                    self._hit_rate(),
                )
                return {
                    "groups": entry["groups"],
                    "confidence": entry["confidence"],
                    "fallback": entry["fallback"],
                }
            else:
                # 过期，删除
                del self._store[key]

        self._misses += 1
        return None

    def set(self, message: str, role: str, groups: List[str],
            confidence: float = 0.0, fallback: bool = False):
        """写入缓存"""
        key = self._make_key(message, role)
        # LRU 淘汰
        while len(self._store) >= MAX_CACHE_SIZE:
            self._store.popitem(last=False)

        self._store[key] = {
            "groups": groups,
            "confidence": confidence,
            "fallback": fallback,
            "cached_at": time.time(),
        }

    def _hit_rate(self) -> float:
        total = self._hits + self._misses
        if total == 0:
            return 0.0
        return self._hits / total * 100

    def stats(self) -> dict:
        return {
            "size": len(self._store),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate_pct": round(self._hit_rate(), 1),
        }


# 全局单例
_intent_cache: Optional[IntentCache] = None


def get_intent_cache() -> IntentCache:
    global _intent_cache
    if _intent_cache is None:
        _intent_cache = IntentCache()
    return _intent_cache
