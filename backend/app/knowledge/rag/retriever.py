"""混合检索器 — 向量召回 (0.6) + BM25 关键词召回 (0.4)

1. 向量检索：使用 qwen3-embedding + ChromaDB cosine 相似度
2. BM25 检索：使用 rank_bm25 对 chunk 语料进行关键词匹配
3. 加权融合：score = 0.6 * vector_score + 0.4 * bm25_score
4. 取总得分最高的 top_k 个
"""

import logging
import re
import time
from typing import List, Optional
from rank_bm25 import BM25Okapi

from .config import TOP_K, VECTOR_WEIGHT, BM25_WEIGHT, EMBEDDING_PROVIDER
from .embedding import create_embedding
from .vector_store import ChromaVectorStore

logger = logging.getLogger("rag_retriever")


class HybridRetriever:
    """混合检索器

    使用方式：
        1. index_chunks(chunks) — 建索引
        2. retrieve(query) — 混合检索
        3. 支持仅向量 / 仅 BM25
    """

    def __init__(self, embedding_fn=None):
        self._embedding_fn = embedding_fn or create_embedding()
        self._vector_store = ChromaVectorStore()
        self._chunks: List[dict] = []         # 全量 chunk 文本（BM25 语料）
        self._bm25: Optional[BM25Okapi] = None
        self._tokenized_corpus: List[List[str]] = []
        self._bm25_initialized = False

        # 尝试从 ChromaDB metadata 恢复 BM25
        self._rebuild_from_storage()

    def _rebuild_from_storage(self):
        """从 ChromaDB 已存储的 metadata 中恢复文本，重建 BM25

        这样进程重启后 BM25 仍然可用，不需要每次都从 JSON 重新索引。
        """
        try:
            count = self._vector_store.count()
            if count == 0:
                return

            import chromadb
            from .config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME
            client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
            col = client.get_collection(CHROMA_COLLECTION_NAME)
            # 读取所有数据（仅文本，用于 BM25）
            all_data = col.get(include=["metadatas"])
            if not all_data or not all_data.get("metadatas"):
                return

            texts = []
            chunks = []
            for md in all_data["metadatas"]:
                text = (md or {}).get("_text", "")
                if text:
                    texts.append(text)
                    chunks.append({"text": text, "metadata": {k: v for k, v in md.items() if k != "_text"}})

            if not texts:
                return

            self._chunks = chunks
            self._tokenized_corpus = [self._tokenize(t) for t in texts]
            self._bm25 = BM25Okapi(self._tokenized_corpus)
            self._bm25_initialized = True
            logger.info("[Retriever] restored %d chunks from storage (bm25 ready)", len(texts))
        except Exception as e:
            logger.debug("[Retriever] restore from storage skipped: %s", e)

    # ── 索引 ──

    def index_chunks(self, chunks: List[dict], batch_size: int = 50):
        """对 chunks 建向量索引 + BM25 索引

        每个 chunk: {"text": str, "metadata": dict, "id": str (可选)}
        """
        if not chunks:
            logger.warning("[Retriever] no chunks to index")
            return

        t0 = time.time()

        # 1. 向量存储（有 DASHSCOPE_API_KEY 时才预计算 embedding）
        docs = []
        texts_for_embed = []
        for i, chunk in enumerate(chunks):
            doc = {
                "id": chunk.get("id") or f"chunk_{i}",
                "text": chunk["text"],
                "metadata": chunk.get("metadata", {}),
            }
            docs.append(doc)
            texts_for_embed.append(chunk["text"])

        _embeddings = None
        try:
            _embeddings = self._embedding_fn.embed_batch(texts_for_embed)
            logger.info("[Retriever] computed %d embeddings", len(_embeddings))
        except Exception as e:
            logger.warning("[Retriever] embedding failed: %s, skip vector", e)

        self._vector_store.add_documents(docs, embeddings=_embeddings)

        # 2. BM25 语料
        self._chunks = chunks
        self._tokenized_corpus = [self._tokenize(chunk["text"]) for chunk in chunks]
        self._bm25 = BM25Okapi(self._tokenized_corpus)
        self._bm25_initialized = True

        elapsed = (time.time() - t0) * 1000
        logger.info("[Retriever] indexed %d chunks (%.0fms)", len(chunks), elapsed)

    def is_indexed(self) -> bool:
        """是否已索引（BM25 就绪即算已索引，向量层可选）"""
        return self._bm25_initialized and len(self._chunks) > 0

    def chunk_count(self) -> int:
        return len(self._chunks)

    # ── 检索 ──

    def retrieve(self, query: str, top_k: int = TOP_K) -> List[dict]:
        """混合检索入口

        返回: [
            {
                "text": str,
                "metadata": dict,
                "score": float,       # 最终加权得分 [0, 1]
                "vector_score": float,
                "bm25_score": float,
            }
        ]
        """
        if not self.is_indexed() or not self._bm25_initialized:
            logger.warning("[Retriever] not indexed yet")
            return []

        t0 = time.time()

        # 1. 向量检索（始终可用，本地 BGE 或远程 qwen3）
        vector_hits = []
        try:
            query_vec = self._embedding_fn.embed(query)
            vector_hits = self._vector_store.similarity_search(
                query_vector=query_vec,
                top_k=top_k * 3,
            )
        except Exception as e:
            logger.warning("[Retriever] vector search skipped: %s", e)

        # 2. BM25 检索（从全量语料搜索）
        tokenized_query = self._tokenize(query)
        bm25_scores = self._bm25.get_scores(tokenized_query)

        # 3. 构建 BM25 命中 map
        bm25_hits = []
        for i, score in enumerate(bm25_scores):
            if score > 0 and i < len(self._chunks):
                bm25_hits.append({
                    "index": i,
                    "text": self._chunks[i]["text"],
                    "metadata": self._chunks[i].get("metadata", {}),
                    "bm25_raw": score,
                })

        # 4. 归一化 BM25 得分到 [0, 1]
        bm25_max = max([h["bm25_raw"] for h in bm25_hits], default=1.0)
        if bm25_max > 0:
            for h in bm25_hits:
                h["bm25_score"] = round(h["bm25_raw"] / bm25_max, 4)

        # 5. 合并向量和 BM25 结果（按 text 去重）
        combined = {}  # text_hash -> record

        for vh in vector_hits:
            text = vh.get("text", "")
            key = hash(text[:200])
            combined[key] = {
                "text": text,
                "metadata": vh.get("metadata", {}),
                "vector_score": vh.get("score", 0.0),
                "bm25_score": 0.0,
            }

        for bh in bm25_hits:
            text = bh["text"]
            key = hash(text[:200])
            if key in combined:
                combined[key]["bm25_score"] = bh["bm25_score"]
            else:
                combined[key] = {
                    "text": text,
                    "metadata": bh["metadata"],
                    "vector_score": 0.0,
                    "bm25_score": bh["bm25_score"],
                }

        # 6. 加权计算最终得分
        for key in combined:
            r = combined[key]
            r["score"] = round(
                VECTOR_WEIGHT * r["vector_score"] + BM25_WEIGHT * r["bm25_score"],
                4,
            )

        # 7. 排序取 top_k
        results = sorted(combined.values(), key=lambda r: r["score"], reverse=True)[:top_k]

        elapsed = (time.time() - t0) * 1000
        logger.info(
            "[Retriever] query='%s' top_k=%d vector_hits=%d bm25_hits=%d final=%d (%.0fms)",
            query[:30], top_k, len(vector_hits), len(bm25_hits), len(results), elapsed,
        )

        return results

    # ── 工具方法 ──

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        """中文分词（简单按字+英文按词拆分），用于 BM25"""
        # 英文单词拆分
        words = re.findall(r"[a-zA-Z0-9]+", text.lower())
        # 中文字符拆分
        chars = re.findall(r"[一-鿿]", text)
        # 去停用字
        stop_chars = {"的", "了", "吗", "呢", "啊", "吧", "是", "在", "和", "与", "或",
                      "有", "我", "你", "他", "她", "它", "这", "那", "什么", "怎么",
                      "如何", "哪些", "请", "帮", "想", "要", "能", "可以", "应该",
                      "需要", "关于", "一个", "没有", "不是", "被", "把", "让", "向",
                      "从", "到", "对", "为", "以", "及", "等", "之", "其", "中"}
        chars = [c for c in chars if c not in stop_chars]
        return words + chars

    def search(self, query: str, top_k: int = TOP_K) -> List[dict]:
        """对外 API — 与 _search_knowledge_entries 兼容的接口

        返回: [
            {
                "id": str,
                "title": str,
                "category": str,
                "content": str,     # chunk text
                "source": str,
                "score": float,
            }
        ]
        """
        results = self.retrieve(query, top_k=top_k)
        output = []
        for r in results:
            meta = r.get("metadata", {}) or {}
            # 从 chunk 文本提取标题
            text = r.get("text", "")
            title = meta.get("title", "")
            if not title and text.startswith("## "):
                title_line = text.split("\n")[0]
                title = title_line.replace("## ", "").strip()
            output.append({
                "id": meta.get("id", meta.get("chunk_index", "")),
                "title": title,
                "category": meta.get("category", ""),
                "content": text,
                "source": meta.get("source", ""),
                "score": r.get("score", 0.0),
            })
        return output
