"""RAG 配置常量"""

import os

# ── 切分策略 ──
CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "50"))

# ── 检索 ──
TOP_K = int(os.getenv("RAG_TOP_K", "5"))

# 混合检索权重
VECTOR_WEIGHT = float(os.getenv("RAG_VECTOR_WEIGHT", "0.6"))
BM25_WEIGHT = float(os.getenv("RAG_BM25_WEIGHT", "0.4"))

# ── Embedding ──
# provider: "local" (BGE) | "dashscope" (qwen3)
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local")
EMBEDDING_MODEL = os.getenv("RAG_EMBEDDING_MODEL", "BAAI/bge-large-zh-v1.5")
EMBEDDING_DIM = int(os.getenv("RAG_EMBEDDING_DIM", "1024"))

# ── 远程 DashScope (阿里云百炼) — 仅 EMBEDDING_PROVIDER=dashscope 时使用 ──
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# ── ChromaDB 持久化 ──
CHROMA_PERSIST_DIR = os.getenv(
    "CHROMA_PERSIST_DIRECTORY",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "chroma_db"),
)
CHROMA_COLLECTION_NAME = "knowledge_base"
