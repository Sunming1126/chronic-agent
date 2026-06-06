"""Shared LLM factory - centralizes ChatOpenAI initialization."""

import logging
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv(override=True)

logger = logging.getLogger(__name__)

# 模块级缓存：(provider, model, streaming, temperature) -> ChatOpenAI
_llm_cache: dict = {}


def create_llm(streaming: bool = False, temperature: float = None) -> ChatOpenAI:
    """Create or reuse a cached ChatOpenAI instance.

    ChatOpenAI is stateless (no per-request state), so the same instance
    can be safely shared across requests. This avoids ~1200ms init cost
    on every Agent creation.
    """
    llm_provider = os.getenv("LLM_PROVIDER", "zhipu")
    temp = temperature if temperature is not None else float(os.getenv("LLM_TEMPERATURE", "0.6"))

    if llm_provider == "zhipu":
        model = os.getenv("ZHIPU_MODEL", "moonshot-v1-8k")
        base_url = os.getenv("LLM_BASE_URL", "https://api.moonshot.cn/v1")
        cache_key = (llm_provider, model, streaming, temp)

        if cache_key not in _llm_cache:
            logger.info("Creating LLM instance provider=zhipu model=%s streaming=%s (will be cached)", model, streaming)
            # 构建 model_kwargs — 禁用思考模式以降低延迟
            kwargs = {}
            if "kimi" in model.lower() or "moonshot" in model.lower():
                kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
            elif "qwen3" in model.lower():
                kwargs["extra_body"] = {"enable_thinking": False}

            _llm_cache[cache_key] = ChatOpenAI(
                model=model,
                temperature=temp,
                api_key=os.getenv("ZHIPU_API_KEY"),
                base_url=base_url,
                streaming=streaming,
                model_kwargs=kwargs,
            )
        return _llm_cache[cache_key]
    else:
        model = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
        cache_key = (llm_provider, model, streaming, temp)

        if cache_key not in _llm_cache:
            logger.info("Creating LLM instance provider=openai model=%s streaming=%s (will be cached)", model, streaming)
            _llm_cache[cache_key] = ChatOpenAI(
                model=model,
                temperature=temp,
                api_key=os.getenv("OPENAI_API_KEY"),
                streaming=streaming,
            )
        return _llm_cache[cache_key]
