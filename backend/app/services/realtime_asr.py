"""腾讯云实时语音识别 (Real-time ASR) WebSocket 客户端

协议文档: 实时语音识别 WebSocket API
- 连接 wss://asr.cloud.tencent.com/asr/v2/{appid}
- 发送 PCM 16kHz 16bit 单声道音频块
- 接收 JSON 格式的实时识别结果

兼容 websockets >= 14 (新版 ClientConnection API, 无 .open 属性)
"""

import os
import time
import hmac
import hashlib
import base64
import uuid
import json
import logging
import asyncio
from urllib.parse import quote

import websockets

logger = logging.getLogger("realtime_asr")

# 腾讯实时 ASR 配置
ASR_WS_HOST = "asr.cloud.tencent.com"
ASR_WS_PATH = "/asr/v2/"


def _is_ws_open(ws) -> bool:
    """兼容新旧 websockets 版本判断连接是否打开"""
    if hasattr(ws, "open"):
        # websockets < 14 (legacy)
        return ws.open
    # websockets >= 14: 用 state 枚举
    try:
        from websockets.protocol import State
        return ws.state == State.OPEN
    except ImportError:
        return True


def _get_asr_credentials():
    """获取 ASR 凭证，优先使用独立的 ASR_* 配置，回退到 TCCC_* 配置"""
    appid = os.getenv("ASR_APPID") or os.getenv("TENCENT_APPID") or os.getenv("TCCC_SDK_APP_ID", "")
    secret_id = os.getenv("ASR_SECRET_ID") or os.getenv("TCCC_SECRET_ID") or os.getenv("TENCENT_SECRET_ID", "")
    secret_key = os.getenv("ASR_SECRET_KEY") or os.getenv("TCCC_SECRET_KEY") or os.getenv("TENCENT_SECRET_KEY", "")
    return appid, secret_id, secret_key


def _build_signed_url() -> str:
    """构建带签名的腾讯实时 ASR WebSocket URL"""
    appid, secret_id, secret_key = _get_asr_credentials()

    if not all([appid, secret_id, secret_key]):
        raise ValueError("缺少腾讯云 ASR 配置: ASR_APPID / ASR_SECRET_ID / ASR_SECRET_KEY")

    logger.info(f"Building ASR URL with AppID={appid}, SecretID={secret_id[:8]}...")

    ts = int(time.time())
    params = {
        "secretid": secret_id,
        "timestamp": str(ts),
        "expired": str(ts + 86400),
        "nonce": str(int(time.time() * 1000)),
        "engine_model_type": "16k_zh",
        "voice_id": uuid.uuid4().hex,
        "voice_format": "1",           # PCM
        "needvad": "1",
        "vad_silence_time": "800",      # 800ms 静音分句
        "filter_dirty": "0",
        "filter_modal": "0",
        "filter_punc": "0",
        "convert_num_mode": "1",
        "word_info": "0",
    }

    # 说话人分离仅部分引擎支持（16k_zh 不支持，16k_zh_large 支持）
    engine = os.getenv("ASR_ENGINE_MODEL", "16k_zh")
    params["engine_model_type"] = engine
    if engine in ("16k_zh_large", "16k_zh_dialect"):
        params["speaker_diarization"] = "1"
        params["speaker_number"] = "2"

    # 按 key 排序拼接查询字符串
    sorted_keys = sorted(params.keys())
    query_str = "&".join(f"{k}={params[k]}" for k in sorted_keys)

    # 签名原文: host/path?query
    sign_str = f"{ASR_WS_HOST}{ASR_WS_PATH}{appid}?{query_str}"

    # HMAC-SHA1 签名
    signature = base64.b64encode(
        hmac.new(secret_key.encode("utf-8"), sign_str.encode("utf-8"), hashlib.sha1).digest()
    ).decode("utf-8")

    # 拼接完整 URL
    url = f"wss://{ASR_WS_HOST}{ASR_WS_PATH}{appid}?{query_str}&signature={quote(signature)}"
    return url


class RealtimeAsrSession:
    """一次实时 ASR 会话，封装与腾讯 WebSocket 的交互"""

    def __init__(self, on_result=None):
        """
        Args:
            on_result: 回调 async def(text: str, is_final: bool, slice_type: int, error: str)
                       slice_type: 0=一句话开始识别, 1=中间, 2=一句话结束
        """
        self.on_result = on_result
        self._ws = None
        self._recv_task = None
        self._full_text = ""       # 累积完整转写文本
        self._current_sentence = ""
        self._connected = False

    @property
    def full_text(self) -> str:
        return self._full_text

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self, timeout: float = 15.0):
        """建立与腾讯 ASR 的 WebSocket 连接"""
        url = _build_signed_url()
        logger.info("Connecting to Tencent realtime ASR...")

        proxy_host = os.getenv("TENCENT_PROXY_HOST", "")
        proxy_port = os.getenv("TENCENT_PROXY_PORT", "")
        if proxy_host and proxy_port:
            logger.info(f"Note: proxy configured ({proxy_host}:{proxy_port}) but websockets lib connects directly")

        # websockets >= 14 参数兼容
        connect_kwargs = {
            "ping_interval": None,
            "max_size": 10 * 1024 * 1024,
            "open_timeout": timeout,
            "close_timeout": 5,
        }

        try:
            self._ws = await asyncio.wait_for(
                websockets.connect(url, **connect_kwargs),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            raise ConnectionError(
                f"腾讯 ASR WebSocket 连接超时({timeout}s)，请检查网络或代理配置"
            )
        except Exception as e:
            raise ConnectionError(f"腾讯 ASR WebSocket 连接失败: {e}")

        self._connected = True
        self._recv_task = asyncio.create_task(self._recv_loop())
        logger.info("Tencent ASR WebSocket connected successfully")

    async def _recv_loop(self):
        """接收腾讯 ASR 返回的识别结果"""
        try:
            async for msg in self._ws:
                try:
                    data = json.loads(msg)
                except json.JSONDecodeError:
                    continue

                code = data.get("code", -1)
                if code != 0:
                    err_msg = data.get("message", "ASR错误")
                    logger.warning(f"ASR error: code={code}, msg={err_msg}")
                    if self.on_result:
                        await self.on_result("", False, -1, err_msg)
                    continue

                result = data.get("result", {})
                slice_type = result.get("slice_type", 0)
                voice_text = result.get("voice_text_str", "")

                if slice_type == 2:
                    # 一句话识别结束 → 追加到完整文本
                    if voice_text:
                        self._full_text += voice_text + "\n"
                    self._current_sentence = ""
                else:
                    self._current_sentence = voice_text

                if self.on_result and voice_text:
                    await self.on_result(voice_text, slice_type == 2, slice_type, None)

        except websockets.exceptions.ConnectionClosed as e:
            logger.info(f"Tencent ASR WebSocket closed: {e}")
        except Exception as e:
            logger.error(f"ASR recv error: {e}")
        finally:
            self._connected = False

    async def send_audio(self, pcm_data: bytes):
        """发送 PCM 音频数据块"""
        if self._ws and _is_ws_open(self._ws):
            try:
                await self._ws.send(pcm_data)
            except Exception as e:
                logger.debug(f"send_audio error: {e}")

    async def finish(self):
        """发送结束信号，等待最终结果"""
        if self._ws and _is_ws_open(self._ws):
            try:
                await self._ws.send(json.dumps({"type": "end"}))
            except Exception as e:
                logger.warning(f"finish send error: {e}")
            # 等待接收任务完成（腾讯会在收到 end 后关闭连接）
            if self._recv_task:
                try:
                    await asyncio.wait_for(self._recv_task, timeout=10)
                except asyncio.TimeoutError:
                    logger.warning("ASR recv task timeout on finish")
                except Exception:
                    pass

    async def close(self):
        """关闭连接"""
        self._connected = False
        if self._recv_task and not self._recv_task.done():
            self._recv_task.cancel()
        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
