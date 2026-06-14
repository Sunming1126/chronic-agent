"""Embedding 适配器 — 支持本地 BGE + 远程 qwen3 双引擎

由 EMBEDDING_PROVIDER 环境变量选择：
- local   → BAAI/bge-large-zh-v1.5（本地，默认）
- dashscope → qwen3-embedding-0.6b（远程 API）
"""

import logging
import time
from typing import List, Optional
from .config import (
    EMBEDDING_PROVIDER,
    EMBEDDING_MODEL,
    EMBEDDING_DIM,
)

logger = logging.getLogger("rag_embedding")


class LocalBgeEmbedding:
    """本地 BGE Embedding（BAAI/bge-large-zh-v1.5）

    使用 sentence-transformers 加载，MPS 加速可用。
    维度 1024，兼容 qwen3-embedding。
    """

    def __init__(self):
        self._model = None
        self._dim = EMBEDDING_DIM
        self._model_name = EMBEDDING_MODEL
        self._cache: dict = {}

    @property
    def model(self):
        if self._model is None:
            t0 = time.time()
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(
                self._model_name,
                device="mps",  # M4 Mac 用 MPS 加速
            )
            elapsed = time.time() - t0
            logger.info("[BGE] loaded %s (%.1fs)", self._model_name, elapsed)
        return self._model

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def model_name(self) -> str:
        return self._model_name

    def embed(self, text: str) -> List[float]:
        cache_key = hash(text)
        if cache_key in self._cache:
            return self._cache[cache_key]

        t0 = time.time()
        vector = self.model.encode(text, normalize_embeddings=True).tolist()
        elapsed = (time.time() - t0) * 1000

        # 维度适配
        if len(vector) > self._dim:
            vector = vector[:self._dim]
        elif len(vector) < self._dim:
            vector = vector + [0.0] * (self._dim - len(vector))

        self._cache[cache_key] = vector
        logger.debug("[BGE] embed len=%d dim=%d (%.0fms)", len(text), len(vector), elapsed)
        return vector

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        t0 = time.time()
        vectors = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()
        elapsed = (time.time() - t0) * 1000

        result = []
        for v in vectors:
            if len(v) > self._dim:
                v = v[:self._dim]
            elif len(v) < self._dim:
                v = v + [0.0] * (self._dim - len(v))
            result.append(v)

        logger.info("[BGE] batch=%d texts (%.0fms)", len(texts), elapsed)
        return result


class Qwen3Embedding:
    """Qwen3 Embedding（远程 API，仅 EMBEDDING_PROVIDER=dashscope 时使用"""

    def __init__(self):
        self._client: Optional = None
        self._dim = EMBEDDING_DIM
        self._model = EMBEDDING_MODEL
        self._cache: dict = {}

    def _ensure_client(self):
        if self._client is None:
            from openai import OpenAI
            from .config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL
            if not DASHSCOPE_API_KEY:
                raise ValueError(
                    "DASHSCOPE_API_KEY 未配置，请在 .env 中设置阿里云百炼 API Key"
                )
            self._client = OpenAI(
                api_key=DASHSCOPE_API_KEY,
                base_url=DASHSCOPE_BASE_URL,
            )

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def model_name(self) -> str:
        return self._model

    def embed(self, text: str) -> List[float]:
        cache_key = hash(text)
        if cache_key in self._cache:
            return self._cache[cache_key]

        self._ensure_client()
        t0 = time.time()
        resp = self._client.embeddings.create(model=self._model, input=text)
        vector = resp.data[0].embedding
        elapsed = (time.time() - t0) * 1000

        if len(vector) > self._dim:
            vector = vector[:self._dim]
        elif len(vector) < self._dim:
            vector = vector + [0.0] * (self._dim - len(vector))

        self._cache[cache_key] = vector
        logger.debug("[Qwen3] embed len=%d dim=%d (%.0fms)", len(text), len(vector), elapsed)
        return vector

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        self._ensure_client()
        t0 = time.time()
        resp = self._client.embeddings.create(model=self._model, input=texts)
        sorted_data = sorted(resp.data, key=lambda d: d.index)
        vectors = [d.embedding for d in sorted_data]
        elapsed = (time.time() - t0) * 1000

        result = []
        for v in vectors:
            if len(v) > self._dim:
                v = v[:self._dim]
            elif len(v) < self._dim:
                v = v + [0.0] * (self._dim - len(v))
            result.append(v)

        logger.info("[Qwen3] batch=%d texts (%.0fms)", len(texts), elapsed)
        return result


# ── 工厂函数 ──

def create_embedding():
    """根据 EMBEDDING_PROVIDER 创建对应的 embedding 实例"""
    provider = EMBEDDING_PROVIDER.lower()
    if provider == "local":
        logger.info("[Embedding] provider=local model=%s", EMBEDDING_MODEL)
        return LocalBgeEmbedding()
    elif provider == "dashscope":
        logger.info("[Embedding] provider=dashscope model=%s", EMBEDDING_MODEL)
        return Qwen3Embedding()
    else:
        logger.warning("[Embedding] unknown provider=%s, fallback to local", provider)
        return LocalBgeEmbedding()
