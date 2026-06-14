"""知识库索引 — 将 knowledge/chronic_disease.json 切分后写入 ChromaDB

用法:
    cd backend && python seed_knowledge.py
"""

import sys
import os
import json
import time

sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from app.knowledge.rag.chunker import RecursiveChunker
from app.knowledge.rag.retriever import HybridRetriever
from app.knowledge.rag.vector_store import ChromaVectorStore
from app.knowledge.rag.config import CHROMA_COLLECTION_NAME


def load_knowledge_json(path: str) -> list:
    """加载知识库 JSON 文件"""
    if not os.path.exists(path):
        # 尝试从项目根目录找
        alt_path = os.path.join(os.path.dirname(__file__), "..", "knowledge", "chronic_disease.json")
        if os.path.exists(alt_path):
            path = alt_path
        else:
            print(f"❌ 未找到知识库文件: {path}")
            sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"📖 加载知识库: {len(data)} 条")
    return data


def index():
    t0 = time.time()

    # 1. 加载知识库
    knowledge_path = os.path.join(os.path.dirname(__file__), "..", "knowledge", "chronic_disease.json")
    entries = load_knowledge_json(knowledge_path)

    # 2. 切分
    print("✂️  切分中...")
    chunker = RecursiveChunker()
    chunks = chunker.chunk_entries(entries)
    print(f"   → {len(chunks)} 个块 (chunk_size=500, overlap=50)")

    # 3. 检查 embedding 配置
    embed_provider = os.getenv("EMBEDDING_PROVIDER", "local")
    print(f"🔧 Embedding 引擎: {embed_provider}")

    # 4. 清除 ChromaDB 集合（删旧重建）
    print("🗑️  清空旧索引...")
    vs = ChromaVectorStore()
    vs.delete_collection()
    # 重新创建 collection
    vs._collection = None  # 强制重新初始化

    # 5. 索引
    print("📦 索引中...")
    retriever = HybridRetriever()
    retriever.index_chunks(chunks)

    count = retriever.chunk_count()
    vs_count = vs.count()
    elapsed = time.time() - t0
    print(f"\n✅ 索引完成！共 {count} 个块 | ChromaDB={vs_count} 条 | 耗时 {elapsed:.1f}s")
    print(f"📂 存储路径: {os.path.dirname(os.path.dirname(__file__))}/chroma_db")
    print(f"🔑 Embedding: {embed_provider} ({os.getenv('RAG_EMBEDDING_MODEL', 'BAAI/bge-large-zh-v1.5')})")


if __name__ == "__main__":
    print("=" * 50)
    print("  慢病知识库索引工具")
    print("=" * 50)
    index()
