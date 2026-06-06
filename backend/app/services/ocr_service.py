"""体检报告识别与解读服务 — 直接使用 Moonshot/Kimi 视觉能力（读图+解读一步完成）"""

import base64
import json
import os

from dotenv import load_dotenv
from loguru import logger

load_dotenv(override=True)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
MAX_PDF_PAGES = 20
ALLOWED_CONTENT_TYPES = {
    "image/jpeg", "image/jpg", "image/png",
    "application/pdf",
}

_SYSTEM_PROMPT = """你是一名资深体检报告解读专家。用户会发送体检报告的图片，请你仔细阅读图片中的所有内容，进行专业的医学结构化分析。

## 输出要求
请严格按照以下 JSON 格式返回（不要包含 markdown 代码块标记，直接返回纯 JSON）：
{
  "overall_items": [
    {"label": "异常指标", "value": "X项", "status": "warning 或 normal"},
    {"label": "正常指标", "value": "X项", "status": "normal"},
    {"label": "风险等级", "value": "低/中等/高", "status": "warning 或 normal"},
    {"label": "健康评分", "value": "XX分", "status": "normal 或 warning"}
  ],
  "abnormal_items": [
    {
      "name": "指标名称",
      "value": "检测值 单位",
      "reference": "参考范围",
      "level": "偏高/偏低/异常",
      "suggestion": "针对该指标的具体建议"
    }
  ],
  "ai_summary": [
    "综合建议1",
    "综合建议2",
    "综合建议3"
  ],
  "summary": "一句话总结"
}

注意事项：
1. 仔细识别图片中的每一个检测指标及其数值
2. abnormal_items 只列出异常指标（超出参考范围的）
3. ai_summary 给出 3-6 条有针对性的综合建议
4. summary 用一句话概括报告结论
5. 直接返回合法 JSON，不要包裹 markdown 代码块"""


class ReportVisionService:
    """使用 Moonshot/Kimi 视觉能力直接识别并解读体检报告（无需 OCR）"""

    def __init__(self):
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        )
        self.model = os.getenv("ZHIPU_VISION_MODEL", "qwen-vl-plus")

    def interpret_image(self, image_bytes: bytes, mime_type: str = "image/png") -> dict:
        """解读单张图片体检报告"""
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        data_url = f"data:{mime_type};base64,{b64}"

        messages = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": data_url}},
                {"type": "text", "text": "请仔细阅读这张体检报告图片，识别所有检测指标并进行结构化解读。"},
            ]},
        ]
        return self._call_llm(messages)

    def interpret_pdf(self, pdf_bytes: bytes) -> dict:
        """解读 PDF 体检报告 — 逐页渲染为图片后发送给 Kimi"""
        import fitz  # PyMuPDF

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_count = min(len(doc), MAX_PDF_PAGES)
        logger.info(f"PDF 共 {len(doc)} 页，解读前 {page_count} 页")

        content = []
        for i in range(page_count):
            page = doc[i]
            pix = page.get_pixmap(dpi=200)
            png_bytes = pix.tobytes("png")
            b64 = base64.b64encode(png_bytes).decode("utf-8")
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64}"},
            })
        doc.close()

        content.append({
            "type": "text",
            "text": f"以上是一份体检报告（共 {page_count} 页），请综合所有页面内容进行结构化解读。",
        })

        messages = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ]
        return self._call_llm(messages)

    def interpret(self, file_bytes: bytes, content_type: str) -> dict:
        """统一入口"""
        if len(file_bytes) > MAX_FILE_SIZE:
            raise ValueError("文件大小超过限制（最大 20MB）")
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise ValueError(f"不支持的文件类型: {content_type}，仅支持 JPG/PNG/PDF")

        if content_type == "application/pdf":
            return self.interpret_pdf(file_bytes)
        else:
            return self.interpret_image(file_bytes, content_type)

    def _call_llm(self, messages: list) -> dict:
        """调用 Moonshot 视觉模型并解析 JSON 返回"""
        logger.info(f"调用 Moonshot 视觉解读, model={self.model}")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.6")),
        )

        content = response.choices[0].message.content.strip()
        logger.info(f"LLM 返回长度: {len(content)}")

        # 去掉 markdown 代码块包裹
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            logger.warning(f"LLM 返回非标准 JSON，尝试提取: {content[:300]}")
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(content[start:end])
            raise ValueError("LLM 返回格式无法解析为 JSON")
