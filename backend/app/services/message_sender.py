"""多渠道消息发送器"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class MessageSender:
    """统一消息发送服务 — 支持多渠道分发"""

    async def send(self, channel: str, phone: str, content: str,
                   extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """发送消息到指定渠道

        Args:
            channel: 渠道类型 (sms/wechat/app/voice)
            phone: 手机号
            content: 消息内容
            extra: 额外参数 (如模板ID、变量等)

        Returns:
            {success: bool, message: str, channel: str}
        """
        handler = {
            "sms": self._send_sms,
            "wechat": self._send_wechat,
            "app": self._send_app_push,
            "voice": self._send_voice,
        }.get(channel)

        if not handler:
            return {"success": False, "message": f"不支持的渠道: {channel}", "channel": channel}

        try:
            result = await handler(phone, content, extra or {})
            logger.info("消息发送成功: channel=%s, phone=%s", channel, phone[-4:])
            return result
        except Exception as e:
            logger.error("消息发送失败: channel=%s, error=%s", channel, str(e))
            return {"success": False, "message": str(e), "channel": channel}

    async def _send_sms(self, phone: str, content: str, extra: dict) -> dict:
        """短信发送 (Mock — 接入实际短信网关时替换)"""
        template_id = extra.get("sms_template_id")
        logger.info("[SMS Mock] phone=%s, template=%s, content=%s", phone[-4:], template_id, content[:50])
        return {"success": True, "message": "短信发送成功(Mock)", "channel": "sms"}

    async def _send_wechat(self, phone: str, content: str, extra: dict) -> dict:
        """微信模板消息 (Mock — 接入微信公众号/小程序时替换)"""
        logger.info("[WeChat Mock] phone=%s, content=%s", phone[-4:], content[:50])
        return {"success": True, "message": "微信消息发送成功(Mock)", "channel": "wechat"}

    async def _send_app_push(self, phone: str, content: str, extra: dict) -> dict:
        """APP 推送 — 通过 WebSocket 推送到在线用户"""
        from .ws_manager import ws_manager
        user_id = extra.get("user_id")
        if user_id:
            await ws_manager.send_to_user(user_id, {
                "type": "notification",
                "title": extra.get("title", "系统消息"),
                "message": content,
                "urgency": extra.get("urgency", "normal"),
            })
        return {"success": True, "message": "APP推送发送成功", "channel": "app"}

    async def _send_voice(self, phone: str, content: str, extra: dict) -> dict:
        """语音外呼 (Mock — 接入语音服务时替换)"""
        logger.info("[Voice Mock] phone=%s, content=%s", phone[-4:], content[:50])
        return {"success": True, "message": "语音外呼发送成功(Mock)", "channel": "voice"}

    def render_template(self, template_content: str, variables: Dict[str, str]) -> str:
        """渲染模板变量 — 将 {{变量名}} 替换为实际值"""
        result = template_content
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result


# 全局单例
message_sender = MessageSender()
