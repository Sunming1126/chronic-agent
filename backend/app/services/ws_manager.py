"""WebSocket连接管理器"""
from typing import Dict, List
from fastapi import WebSocket
import json
import asyncio


class ConnectionManager:
    """管理WebSocket连接"""

    def __init__(self):
        # user_id -> list of WebSocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id] = [
                ws for ws in self.active_connections[user_id] if ws != websocket
            ]
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_alert(self, user_id: int, alert_data: dict):
        """向指定用户推送预警（兼容旧接口）"""
        await self.send_event(user_id, "new_alert", alert_data)

    async def send_event(self, user_id: int, event_type: str, data: dict):
        """向指定用户推送任意事件类型"""
        if user_id not in self.active_connections:
            return

        payload = {"type": event_type, **data}
        disconnected = []
        for ws in self.active_connections[user_id]:
            try:
                await ws.send_json(payload)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.disconnect(ws, user_id)

    async def broadcast_event(self, event_type: str, data: dict):
        """广播事件给所有连接的用户"""
        for user_id in list(self.active_connections.keys()):
            await self.send_event(user_id, event_type, data)

    @property
    def connected_user_ids(self) -> list:
        """获取所有已连接的用户ID"""
        return list(self.active_connections.keys())


# Global singleton
ws_manager = ConnectionManager()
