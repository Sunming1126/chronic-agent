"""进程内异步事件总线 - 发布/订阅模式"""

import asyncio
import traceback
from typing import Dict, List, Callable, Any
from datetime import datetime

# 事件类型常量
EVENT_HEALTH_DATA_CREATED = "health_data.created"
EVENT_ALERT_CREATED = "alert.created"
EVENT_ALERT_UNHANDLED = "alert.unhandled"
EVENT_FOLLOW_UP_OVERDUE = "follow_up.overdue"
EVENT_FOLLOW_UP_UPCOMING = "follow_up.upcoming"
EVENT_INTERVENTION_NEEDED = "intervention.needed"
EVENT_PUSH_TRIGGERED = "push.triggered"
EVENT_DAILY_SUMMARY = "daily_summary.generated"
EVENT_NOTIFICATION_CREATED = "notification.created"


class EventBus:
    """进程内异步事件总线"""

    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}
        self._event_log: List[dict] = []
        self._main_loop: asyncio.AbstractEventLoop = None

    def subscribe(self, event_type: str, handler: Callable):
        """订阅事件"""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        print(f"[EventBus] subscribed: {event_type} -> {handler.__name__}")

    def unsubscribe(self, event_type: str, handler: Callable):
        """取消订阅"""
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h != handler
            ]

    async def publish(self, event_type: str, payload: dict = None):
        """发布事件，异步调用所有订阅者"""
        payload = payload or {}
        payload["_event_type"] = event_type
        payload["_timestamp"] = datetime.now().isoformat()

        handlers = self._handlers.get(event_type, [])
        if not handlers:
            return

        print(f"[EventBus] publishing: {event_type} -> {len(handlers)} handler(s)")

        for handler in handlers:
            try:
                result = handler(payload)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                print(f"[EventBus] handler error ({handler.__name__}): {e}")
                traceback.print_exc()

    def publish_nowait(self, event_type: str, payload: dict = None):
        """非阻塞发布事件（在同步上下文中使用，包括线程池）"""
        try:
            loop = asyncio.get_running_loop()
            # 当前线程有运行中的事件循环（async context）
            asyncio.ensure_future(self.publish(event_type, payload), loop=loop)
        except RuntimeError:
            # 当前线程没有运行中的事件循环（sync endpoint 在线程池中）
            # 尝试获取主线程的事件循环
            try:
                loop = self._main_loop
                if loop and loop.is_running():
                    asyncio.run_coroutine_threadsafe(self.publish(event_type, payload), loop)
                else:
                    print(f"[EventBus] no event loop for publish_nowait: {event_type}")
            except AttributeError:
                print(f"[EventBus] main_loop not set, skipping: {event_type}")

    def set_main_loop(self, loop: asyncio.AbstractEventLoop):
        """设置主事件循环引用（在应用启动时调用）"""
        self._main_loop = loop

    @property
    def handler_count(self) -> Dict[str, int]:
        return {k: len(v) for k, v in self._handlers.items()}


# 全局单例
event_bus = EventBus()
