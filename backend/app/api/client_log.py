"""接收前端日志，写入 logs/frontend.log"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
import logging
import logging.handlers
from pathlib import Path

router = APIRouter(prefix="/api/log", tags=["log"])

# 独立的前端日志 logger → frontend.log
_log_dir = Path(__file__).resolve().parent.parent.parent / "logs"
_log_dir.mkdir(exist_ok=True)

_fe_logger = logging.getLogger("frontend")
_fe_logger.propagate = False  # 不往根 logger 传播，避免混入后端日志
_fe_handler = logging.handlers.TimedRotatingFileHandler(
    _log_dir / "frontend.log", when="midnight", backupCount=7, encoding="utf-8"
)
_fe_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%Y-%m-%d %H:%M:%S"))
_fe_logger.addHandler(_fe_handler)
_fe_logger.setLevel(logging.DEBUG)


class LogEntry(BaseModel):
    ts: str
    level: str
    tag: str
    msg: str


class ClientLogRequest(BaseModel):
    entries: List[LogEntry]


@router.post("/client")
async def receive_client_logs(req: ClientLogRequest):
    """批量接收前端日志"""
    for e in req.entries:
        level = getattr(logging, e.level.upper(), logging.INFO)
        _fe_logger.log(level, "[%s] %s  (client_ts=%s)", e.tag, e.msg, e.ts)
    return {"received": len(req.entries)}
