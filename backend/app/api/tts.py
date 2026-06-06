"""TTS 语音合成 API"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import logging

from ..services.tts_service import synthesize_speech, get_available_voices, VOICE_OPTIONS, DEFAULT_VOICE

logger = logging.getLogger("tts")

router = APIRouter(prefix="/api/tts", tags=["tts"])


class TTSRequest(BaseModel):
    """TTS 合成请求"""
    text: str
    voice: Optional[str] = DEFAULT_VOICE
    rate: Optional[str] = "+0%"
    pitch: Optional[str] = "+0Hz"


@router.post("/synthesize")
async def tts_synthesize(req: TTSRequest):
    """合成语音，返回 MP3 音频流"""
    if not req.text.strip():
        return {"error": "文本不能为空"}

    # 限制单次合成文本长度
    text = req.text[:500]

    return StreamingResponse(
        synthesize_speech(text, req.voice or DEFAULT_VOICE, req.rate or "+0%", req.pitch or "+0Hz"),
        media_type="audio/mpeg",
        headers={
            "Cache-Control": "no-cache",
            "Content-Disposition": "inline",
        }
    )


@router.get("/voices")
async def list_voices():
    """获取可用的中文语音列表"""
    voices = await get_available_voices()
    return {
        "voices": voices,
        "shortcuts": VOICE_OPTIONS,
        "default": DEFAULT_VOICE,
    }
