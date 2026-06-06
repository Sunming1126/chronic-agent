"""工具注册器 - 工具发现与调用统计包装"""

from typing import List, Callable


class ToolRegistry:
    """工具注册中心，支持模块发现和统计"""

    def __init__(self):
        self._modules: List[Callable] = []

    def register_module(self, register_fn: Callable):
        """注册一个工具模块的 register 函数"""
        self._modules.append(register_fn)

    def get_all_tools(self, db, user_id) -> list:
        """汇总所有模块的工具"""
        all_tools = []
        for register_fn in self._modules:
            all_tools.extend(register_fn(db, user_id))
        return all_tools

    def list_modules(self) -> List[str]:
        """列出所有已注册模块名"""
        return [fn.__module__ for fn in self._modules]
