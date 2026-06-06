"""Edge TTS 语音合成服务"""

import edge_tts
import logging

logger = logging.getLogger("tts")

# 可用中文语音列表
VOICE_OPTIONS = {
    "xiaoxiao": "zh-CN-XiaoxiaoNeural",       # 女声（活泼）
    "xiaoyi": "zh-CN-XiaoyiNeural",           # 女声（温柔）
    "yunjian": "zh-CN-YunjianNeural",          # 男声（沉稳）
    "yunxi": "zh-CN-YunxiNeural",              # 男声（活泼）
    "yunxia": "zh-CN-YunxiaNeural",            # 男声（少年）
    "yunyang": "zh-CN-YunyangNeural",          # 男声（新闻）
}

DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"


async def synthesize_speech(text: str, voice: str = DEFAULT_VOICE, rate: str = "+0%", pitch: str = "+0Hz"):
    """流式返回 MP3 音频字节

    Args:
        text: 要合成的文本
        voice: 语音名称（完整 ID 或短名）
        rate: 语速，如 "+10%", "-5%"
        pitch: 音调，如 "+5Hz", "-2Hz"
    """
    # 支持短名映射
    if voice in VOICE_OPTIONS:
        voice = VOICE_OPTIONS[voice]

    logger.info("TTS 合成: voice=%s text=%s rate=%s", voice, text[:50], rate)
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            yield chunk["data"]


async def get_available_voices():
    """获取所有可用的中文语音"""
    voices = await edge_tts.list_voices()
    cn_voices = [v for v in voices if v["Locale"].startswith("zh-CN")]
    return cn_voices
