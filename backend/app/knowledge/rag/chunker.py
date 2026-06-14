"""递归切分器 — 按章节标题 → 空行 → 句号 → 逗号顺序递归切分"""

import re
import logging
from typing import List, Optional

from .config import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger("rag_chunker")


class RecursiveChunker:
    """递归字符切分器

    切分顺序（优先级从高到低）：
    1. 章节标题（##、### 等 Markdown 标题）
    2. 空行（\n\n）
    3. 句号/问号/感叹号（。！？）
    4. 逗号/顿号（，、）

    切分后合并成 chunk_size 大小的块，块间 overlap 字符。
    """

    # 分隔符按优先级排列
    SEPARATORS = [
        (r"\n{2,}(?=#{1,6}\s)", "chapter"),     # 标题前空行 → 标题
        (r"\n\n", "paragraph"),                   # 空行 → 段落
        (r"(?<=[。！？])", "sentence"),            # 句尾 → 句子
        (r"(?<=[，、；])", "clause"),             # 逗号/顿号 → 分句
        (r"(?<=\n)", "line"),                     # 换行 → 行
    ]

    def __init__(self, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.overlap = min(overlap, chunk_size // 2)

    def chunk_text(self, text: str, metadata: Optional[dict] = None) -> List[dict]:
        """对单段文本递归切分，返回 chunk 列表

        每个 chunk: {"text": str, "metadata": dict}
        """
        if not text or not text.strip():
            return []

        raw_chunks = self._recursive_split(text.strip())

        # 合并太小的块，切分太大的块
        merged = self._merge_chunks(raw_chunks)

        result = []
        for i, chunk_text in enumerate(merged):
            result.append({
                "text": chunk_text,
                "metadata": {
                    **(metadata or {}),
                    "chunk_index": i,
                },
            })

        return result

    def _recursive_split(self, text: str, sep_index: int = 0) -> List[str]:
        """递归切分 — 从高优先级分隔符开始，切不动再降级"""
        if len(text) <= self.chunk_size:
            return [text]

        if sep_index >= len(self.SEPARATORS):
            # 所有分隔符都用完了，按 chunk_size 硬切
            return self._hard_split(text)

        pattern, name = self.SEPARATORS[sep_index]
        parts = re.split(pattern, text)

        # 如果只切出一块或分隔符没命中，降级
        if len(parts) <= 1:
            return self._recursive_split(text, sep_index + 1)

        # 对每部分递归切分（保留分隔符在片段开头，保持可读性）
        result = []
        for part in parts:
            if not part.strip():
                continue
            result.extend(self._recursive_split(part.strip(), sep_index + 1))

        return result

    def _hard_split(self, text: str) -> List[str]:
        """兜底：按 chunk_size 硬切，带 overlap"""
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            if end >= len(text):
                chunks.append(text[start:])
                break
            chunks.append(text[start:end])
            start = end - self.overlap
        return chunks

    def _merge_chunks(self, chunks: List[str]) -> List[str]:
        """合并过小的块，分割过大的块"""
        merged = []
        buffer = ""

        for chunk in chunks:
            # 单块还太大，先硬切
            if len(chunk) > self.chunk_size * 1.5:
                if buffer:
                    merged.append(buffer)
                    buffer = ""
                merged.extend(self._hard_split(chunk))
                continue

            # 累积到 buffer
            if not buffer:
                buffer = chunk
            elif len(buffer) + len(chunk) <= self.chunk_size * 1.2:
                buffer += chunk
            else:
                merged.append(buffer)
                buffer = chunk

        if buffer:
            merged.append(buffer)

        # 对最后一块补 overlap（从上一块末尾取 overlap 字符）
        result = []
        for i, chunk in enumerate(merged):
            if i > 0 and self.overlap > 0:
                prev = merged[i - 1]
                overlap_text = prev[-self.overlap:] if len(prev) > self.overlap else prev
                chunk = overlap_text + chunk
            result.append(chunk)

        return result

    def chunk_entries(self, entries: List[dict],
                      title_field: str = "title",
                      content_field: str = "content",
                      extra_fields: Optional[List[str]] = None) -> List[dict]:
        """将一批知识条目切分成块

        参数:
        - entries: 知识条目列表
        - title_field: 标题字段名
        - content_field: 内容字段名
        - extra_fields: 额外保留在 metadata 中的字段

        返回: chunk 列表
        """
        all_chunks = []
        extra_fields = extra_fields or ["id", "category", "source", "severity_relevance", "keywords"]

        for entry in entries:
            title = entry.get(title_field, "")
            content = entry.get(content_field, "")

            # 标题 + 内容组合，标题本身作为重要元信息
            text = f"## {title}\n\n{content}" if title else content

            metadata = {}
            for field in extra_fields:
                if field in entry:
                    val = entry[field]
                    # ChromaDB metadata 只支持 str/int/float/bool，转换 list/dict 为字符串
                    if isinstance(val, (list, dict)):
                        val = str(val)
                    metadata[field] = val

            chunks = self.chunk_text(text, metadata=metadata)
            for c in chunks:
                # 把 title 单独存到 metadata，方便显示
                if title:
                    c["metadata"]["title"] = title
            all_chunks.extend(chunks)

        logger.info("[Chunker] %d entries → %d chunks", len(entries), len(all_chunks))
        return all_chunks
