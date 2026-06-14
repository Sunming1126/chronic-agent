"""向量存储抽象层 — ChromaDB 实现，预留 Milvus 接口

如需切换到 Milvus，实现 AbstractVectorStore 接口即可。

embedding 策略：
- DASHSCOPE_API_KEY 已设置 → 预计算 qwen3-embedding 传入 ChromaDB
- 无 Key → 不写入向量，仅靠 BM25 检索
"""

import logging
import os
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from .config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, EMBEDDING_PROVIDER, EMBEDDING_DIM

logger = logging.getLogger("rag_vector_store")


class _FixedDimEmbedding:
    """ChromaDB 兼容的 embedding 函数

    根据 EMBEDDING_PROVIDER 自动选择本地 BGE 或远程 qwen3。
    """

    def __init__(self):
        self._embedder = None
        self._dim = EMBEDDING_DIM

    def _get_embedder(self):
        if self._embedder is None:
            from .embedding import create_embedding
            self._embedder = create_embedding()
        return self._embedder

    def __call__(self, input):
        """兼容 ChromaDB 0.4.22 的 signature 检查（self, input）"""
        return self._get_embedder().embed_batch(input)


class AbstractVectorStore(ABC):
    """向量存储抽象接口 — 支持 ChromaDB / Milvus 等后端"""

    @abstractmethod
    def add_documents(self, documents: List[Dict[str, Any]], embeddings: Optional[List[List[float]]] = None):
        """添加文档"""
        ...

    @abstractmethod
    def similarity_search(self, query_vector: List[float], top_k: int = 5) -> List[Dict]:
        """返回 [{id, text, metadata, score}]"""
        ...

    @abstractmethod
    def count(self) -> int:
        ...

    @abstractmethod
    def delete_collection(self):
        ...


class ChromaVectorStore(AbstractVectorStore):
    """ChromaDB 向量存储实现 — 使用 _FixedDimEmbedding 避免模型下载"""

    def __init__(self):
        self._embedding_fn = _FixedDimEmbedding()
        self._collection = None

    @property
    def collection(self):
        if self._collection is None:
            persist_dir = CHROMA_PERSIST_DIR
            os.makedirs(persist_dir, exist_ok=True)
            logger.info("[Chroma] persist_dir=%s", persist_dir)
            import chromadb
            client = chromadb.PersistentClient(path=persist_dir)

            try:
                self._collection = client.get_collection(
                    CHROMA_COLLECTION_NAME,
                    embedding_function=self._embedding_fn,
                )
                logger.info("[Chroma] loaded existing collection '%s' (count=%d)",
                            CHROMA_COLLECTION_NAME, self._collection.count())
            except Exception:
                self._collection = client.create_collection(
                    CHROMA_COLLECTION_NAME,
                    embedding_function=self._embedding_fn,
                    metadata={"hnsw:space": "cosine"},
                )
                logger.info("[Chroma] created new collection '%s'", CHROMA_COLLECTION_NAME)

        return self._collection

    def add_documents(self, documents: List[Dict[str, Any]],
                      embeddings: Optional[List[List[float]]] = None):
        """批量添加文档

        每个 doc:
          id: str
          text: str
          metadata: dict

        embeddings: 可选，预计算的 qwen3 向量（与 documents 顺序一致）
        """
        if not documents:
            return

        ids = []
        texts = []
        metadatas = []

        for i, doc in enumerate(documents):
            ids.append(str(doc.get("id", f"chunk_{i}")))
            texts.append(doc.get("text", ""))
            metadatas.append(doc.get("metadata", {}))

        # 始终存储文本到 metadata（用于 BM25 重建）
        for i, md in enumerate(metadatas):
            md["_text"] = texts[i]

        kwargs = {"ids": ids, "documents": texts, "metadatas": metadatas}
        if embeddings:
            kwargs["embeddings"] = embeddings

        self.collection.add(**kwargs)
        mode = "with vectors" if embeddings else "text-only"
        logger.info("[Chroma] added %d docs (%s), total=%d",
                    len(documents), mode, self.collection.count())

    def similarity_search(self, query_vector: List[float], top_k: int = 5) -> List[Dict]:
        """向量相似度搜索 — 需要预计算的 query_vector"""
        count = self.collection.count()
        if count == 0 or not query_vector:
            return []

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=min(top_k, count),
        )

        hits = []
        if results.get("ids") and results["ids"][0]:
            for i in range(len(results["ids"][0])):
                hits.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i] if results.get("documents") else "",
                    "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                    "score": (1.0 - results["distances"][0][i]) if results.get("distances") else 0.0,
                })

        return hits

    def count(self) -> int:
        try:
            return self.collection.count()
        except Exception:
            return 0

    def delete_collection(self):
        import chromadb
        client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        try:
            client.delete_collection(CHROMA_COLLECTION_NAME)
            logger.info("[Chroma] deleted collection '%s'", CHROMA_COLLECTION_NAME)
        except Exception:
            pass
        self._collection = None
