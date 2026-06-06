"""基于令牌桶算法的内存限流器 (asyncio兼容)"""

import asyncio
import logging
import time
from typing import Dict, Tuple

from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 令牌桶实现
# ---------------------------------------------------------------------------

class TokenBucket:
    """单个令牌桶: 按固定速率补充令牌, 请求消耗令牌."""

    __slots__ = ("max_tokens", "refill_rate", "_tokens", "_last_refill")

    def __init__(self, max_tokens: int, refill_rate: float) -> None:
        """
        Args:
            max_tokens:   桶容量 (突发上限)
            refill_rate:  每秒补充的令牌数
        """
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self._tokens = float(max_tokens)
        self._last_refill = time.monotonic()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.max_tokens, self._tokens + elapsed * self.refill_rate)
        self._last_refill = now

    def consume(self) -> bool:
        """尝试消耗一个令牌. 成功返回 True, 限流返回 False."""
        self._refill()
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    @property
    def last_activity(self) -> float:
        return self._last_refill


# ---------------------------------------------------------------------------
# 限流器管理 (per-key + per-IP)
# ---------------------------------------------------------------------------

class RateLimiterStore:
    """管理所有限流桶, 并定期清理过期桶."""

    def __init__(self, cleanup_interval: int = 300) -> None:
        """
        Args:
            cleanup_interval: 清理过期桶的间隔秒数 (默认5分钟)
        """
        # key: (limiter_key, client_ip) -> TokenBucket
        self._buckets: Dict[Tuple[str, str], TokenBucket] = {}
        self._lock = asyncio.Lock()
        self._cleanup_interval = cleanup_interval
        self._cleanup_task: asyncio.Task | None = None

    # -- 生命周期 ----------------------------------------------------------

    def start_cleanup(self) -> None:
        """启动后台清理任务 (需在事件循环中调用)."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("限流桶清理任务已启动, 间隔 %ds", self._cleanup_interval)

    async def shutdown(self) -> None:
        """关闭清理任务."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        self._buckets.clear()
        logger.info("限流器已关闭")

    # -- 核心方法 ----------------------------------------------------------

    async def acquire(
        self,
        key: str,
        client_ip: str,
        max_requests: int,
        window_seconds: int,
    ) -> bool:
        """
        尝试获取令牌.

        Args:
            key:            限流器名称 (如 'login', 'llm')
            client_ip:      客户端IP
            max_requests:   窗口内最大请求数 (桶容量)
            window_seconds: 时间窗口秒数

        Returns:
            True 表示放行, False 表示限流.
        """
        bucket_key = (key, client_ip)
        refill_rate = max_requests / window_seconds

        async with self._lock:
            bucket = self._buckets.get(bucket_key)
            if bucket is None:
                bucket = TokenBucket(max_tokens=max_requests, refill_rate=refill_rate)
                self._buckets[bucket_key] = bucket

            allowed = bucket.consume()

        if not allowed:
            logger.warning(
                "限流触发: key=%s, ip=%s, 上限=%d/%ds",
                key, client_ip, max_requests, window_seconds,
            )
        return allowed

    # -- 清理 --------------------------------------------------------------

    async def _cleanup_loop(self) -> None:
        """定期移除长时间无活动的桶."""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("限流桶清理异常")

    async def _cleanup_expired(self) -> None:
        """移除超过 2 倍清理间隔未活动的桶."""
        threshold = time.monotonic() - self._cleanup_interval * 2
        async with self._lock:
            expired_keys = [
                k for k, b in self._buckets.items()
                if b.last_activity < threshold
            ]
            for k in expired_keys:
                del self._buckets[k]
        if expired_keys:
            logger.info("已清理 %d 个过期限流桶", len(expired_keys))


# ---------------------------------------------------------------------------
# 全局单例
# ---------------------------------------------------------------------------

_store = RateLimiterStore()


def get_rate_limiter_store() -> RateLimiterStore:
    """获取全局限流器存储实例."""
    return _store


# ---------------------------------------------------------------------------
# FastAPI 依赖工厂
# ---------------------------------------------------------------------------

def _extract_client_ip(request: Request) -> str:
    """从请求中提取客户端真实IP."""
    # 优先从反向代理头获取
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    # 回退到直连地址
    return request.client.host if request.client else "unknown"


def rate_limit(key: str, max_requests: int, window_seconds: int):
    """
    限流依赖工厂.

    用法::

        @router.post("/login")
        async def login(
            ...,
            _=Depends(rate_limit("login", 5, 60)),
        ):
            ...

    Args:
        key:            限流器名称
        max_requests:   窗口内最大请求数
        window_seconds: 时间窗口秒数

    Returns:
        FastAPI Depends 兼容的异步函数.
    """

    async def _rate_limit_dep(request: Request) -> None:
        store = get_rate_limiter_store()
        # 确保清理任务已启动
        store.start_cleanup()

        client_ip = _extract_client_ip(request)
        allowed = await store.acquire(key, client_ip, max_requests, window_seconds)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"请求过于频繁，请稍后再试 (限制: {max_requests}次/{window_seconds}秒)",
            )

    return _rate_limit_dep


# ---------------------------------------------------------------------------
# 预置限流器
# ---------------------------------------------------------------------------

login_rate_limit = rate_limit("login", max_requests=5, window_seconds=60)
"""登录接口限流: 每IP 5次/分钟"""

llm_rate_limit = rate_limit("llm", max_requests=10, window_seconds=60)
"""LLM调用限流: 每IP 10次/分钟"""
