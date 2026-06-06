"""FastAPI主应用"""

import sys

# ========== Windows 控制台 UTF-8 修复 ==========
# Windows 默认使用 GBK 编码，遇到 emoji 等字符会崩溃
# 在所有 import 之前执行，确保 logging / print 都走 UTF-8
if sys.platform == "win32":
    for _stream_name in ("stdout", "stderr"):
        _stream = getattr(sys, _stream_name, None)
        if _stream and hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
import json
import os
import logging
import logging.handlers
from pathlib import Path
from dotenv import load_dotenv

# ========== 统一日志配置 ==========
LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "backend.log"

_fmt = logging.Formatter(
    fmt="%(asctime)s %(levelname)-5s [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# 文件 handler：按天滚动，保留 7 天
_file_h = logging.handlers.TimedRotatingFileHandler(
    LOG_FILE, when="midnight", backupCount=7, encoding="utf-8"
)
_file_h.setFormatter(_fmt)
_file_h.setLevel(logging.DEBUG)

# 控制台 handler
_console_h = logging.StreamHandler()
_console_h.setFormatter(_fmt)
_console_h.setLevel(logging.INFO)

# 配置根 logger
logging.root.setLevel(logging.INFO)
logging.root.addHandler(_file_h)
logging.root.addHandler(_console_h)

# 降低第三方库噪音
for _noisy in ("httpcore", "httpx", "openai", "urllib3", "asyncio", "sqlalchemy.engine.Engine"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

logger = logging.getLogger("main")

from .database import init_db
from .services.ws_manager import ws_manager
from .services.scheduler import scheduler_service
from .services.event_handlers import register_all_handlers
from .core.deps import get_current_user
from .core.security import decode_access_token
from .api import (
    chat_router, health_router, user_router,
    medication_router, diet_router, exercise_router,
    report_router, goal_router, dashboard_router,
    patient_router, alert_router, device_router,
    follow_up_router, intervention_router, education_router,
    evaluation_router,
    auth_router, sys_user_router, sys_role_router, sys_menu_router,
    exam_router, agent_tool_router,
    report_interpret_router, smart_push_router, diet_plan_router,
    exercise_prescription_router, mental_health_router, home_stats_router,
    notification_router,
    ai_preference_router,
    followup_task_router,
    followup_workload_router,
    followup_workstation_router,
    followup_call_router,
    followup_trace_router,
    followup_stats_router,
    key_population_router,
    patient_mgmt_router,
    voice_call_router,
    voice_call_audio_router,
    client_log_router,
    questionnaire_router,
    patient_tag_router,
    blacklist_router,
    knowledge_router,
    batch_message_router,
    satisfaction_router,
    performance_router,
    health_map_router,
    monitor_screen_router,
    workstation_router,
    agent_stats_router,
    outpatient_patient_router,
    inpatient_patient_router,
    tts_router,
    stats_report_router,
    followup_path_router,
    custom_edu_router,
    encounter_router,
)

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    logger.info("[startup] init database...")
    init_db()
    logger.info("[startup] database ready")

    # 设置事件总线的主事件循环引用（让同步端点也能发布事件）
    from .services.event_bus import event_bus
    event_bus.set_main_loop(asyncio.get_running_loop())

    # 注册事件处理器
    logger.info("[startup] registering event handlers...")
    register_all_handlers()
    logger.info("[startup] event handlers registered")

    # 启动定时调度器
    logger.info("[startup] starting scheduler...")
    scheduler_service.start()
    logger.info("[startup] scheduler started")

    yield

    # 关闭调度器
    scheduler_service.shutdown()
    logger.info("[shutdown] app closed")


# 创建FastAPI应用
app = FastAPI(
    title=os.getenv("APP_NAME", "随智AI 慢病健康管理平台"),
    version=os.getenv("APP_VERSION", "2.0.0"),
    description="随智AI - 基于LangChain的慢病健康管理平台",
    lifespan=lifespan
)

# 配置CORS — 支持 JSON 数组或逗号分隔格式
_cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
try:
    origins = json.loads(_cors_raw) if _cors_raw.strip().startswith("[") else [o.strip() for o in _cors_raw.split(",") if o.strip()]
except (json.JSONDecodeError, ValueError):
    origins = [o.strip() for o in _cors_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 路由注册 ==========
# 需要认证的路由统一注入 Depends(get_current_user)
_auth_deps = [Depends(get_current_user)]

_authenticated_routers = [
    chat_router, health_router, user_router,
    medication_router, diet_router, exercise_router,
    report_router, goal_router, dashboard_router,
    patient_router, alert_router, device_router,
    follow_up_router, intervention_router, education_router,
    evaluation_router,
    sys_user_router, sys_role_router, sys_menu_router,
    exam_router, agent_tool_router,
    report_interpret_router, smart_push_router, diet_plan_router,
    exercise_prescription_router, mental_health_router, home_stats_router,
    notification_router, ai_preference_router,
    followup_task_router, followup_workload_router,
    followup_workstation_router, followup_call_router,
    followup_trace_router, followup_stats_router,
    key_population_router, patient_mgmt_router,
    voice_call_router,
    questionnaire_router,
    patient_tag_router,
    blacklist_router,
    knowledge_router,
    batch_message_router,
    satisfaction_router,
    performance_router,
    health_map_router,
    monitor_screen_router,
    workstation_router,
    agent_stats_router,
    outpatient_patient_router,
    inpatient_patient_router,
    tts_router,
    stats_report_router,
    followup_path_router,
    custom_edu_router,
    encounter_router,
]
for r in _authenticated_routers:
    app.include_router(r, dependencies=_auth_deps)

# 无需认证的路由（音频播放通过 query param token 认证）
app.include_router(auth_router)
app.include_router(client_log_router)
app.include_router(voice_call_audio_router)


@app.get("/")
def read_root():
    """根路径"""
    return {
        "message": "随智AI 慢病健康管理平台API",
        "version": os.getenv("APP_VERSION", "2.0.0"),
        "docs": "/docs",
        "status": "running"
    }


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy"}


async def _ws_authenticate(websocket: WebSocket, token: str = Query(default=None)) -> int | None:
    """验证 WebSocket 连接的 token，返回 user_id 或 None"""
    if not token:
        await websocket.close(code=4001, reason="缺少认证token")
        return None
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        await websocket.close(code=4001, reason="token无效或已过期")
        return None
    return int(payload["sub"])


@app.websocket("/ws/realtime-asr")
async def websocket_realtime_asr(websocket: WebSocket, token: str = Query(default=None)):
    """WebSocket端点 - 浏览器麦克风录音实时 ASR

    协议：
    1. 前端连接时传 token 认证
    2. 前端先发送 JSON 配置消息: {"type":"start","patient_id":123,"plan_id":null,"operator_name":"xxx"}
    3. 前端持续发送 PCM 二进制帧 (16kHz, 16bit, mono)
    4. 后端实时返回 JSON: {"type":"transcript","text":"...","is_final":true/false}
    5. 前端发送 {"type":"end"} 结束录音
    6. 后端完成 ASR → LLM 提取 → 返回 {"type":"result","session_id":...,"extracted_data":{...}}
    """
    auth_uid = await _ws_authenticate(websocket, token)
    if auth_uid is None:
        return

    await websocket.accept()

    from .services.realtime_asr import RealtimeAsrSession
    from .database.base import SessionLocal
    from .models.voice_call import VoiceCallSession
    from .models.call_log import CallLog
    from .models.user import User
    from .models.blacklist import Blacklist
    from .api.voice_call import _extract_followup_data

    patient_id = None
    plan_id = None
    operator_name = ""
    asr_session = None
    recording_start = None

    async def on_asr_result(text: str, is_final: bool, slice_type: int, error: str = None):
        """将腾讯 ASR 结果转发给前端"""
        try:
            if error:
                await websocket.send_json({"type": "error", "message": error})
            else:
                await websocket.send_json({
                    "type": "transcript",
                    "text": text,
                    "is_final": is_final,
                    "slice_type": slice_type,
                })
        except Exception:
            pass

    try:
        while True:
            message = await websocket.receive()

            if "text" in message:
                data = json.loads(message["text"])
                msg_type = data.get("type")

                if msg_type == "start":
                    patient_id = data.get("patient_id")
                    plan_id = data.get("plan_id")
                    operator_name = data.get("operator_name", "")

                    # 黑名单检查
                    db = SessionLocal()
                    try:
                        blacklisted = db.query(Blacklist.id).filter(
                            Blacklist.patient_id == patient_id,
                            Blacklist.is_active == True,
                            Blacklist.type.in_(["death", "no_contact", "refusal"]),
                        ).first()
                        if blacklisted:
                            await websocket.send_json({"type": "error", "message": "该患者在黑名单中"})
                            await websocket.close()
                            return
                    finally:
                        db.close()

                    # 初始化 ASR 会话
                    asr_session = RealtimeAsrSession(on_result=on_asr_result)
                    try:
                        await asr_session.connect()
                        recording_start = __import__("datetime").datetime.now()
                        await websocket.send_json({"type": "ready"})
                    except Exception as e:
                        logger.error(f"ASR connect failed: {e}")
                        await websocket.send_json({"type": "error", "message": f"ASR 连接失败: {e}"})
                        await websocket.close()
                        return

                elif msg_type == "end":
                    # 结束录音
                    if asr_session:
                        await websocket.send_json({"type": "status", "step": "finishing_asr"})
                        await asr_session.finish()

                        full_transcript = asr_session.full_text.strip()
                        if not full_transcript:
                            await websocket.send_json({"type": "error", "message": "未识别到有效语音"})
                            break

                        # 发送完整转写
                        await websocket.send_json({
                            "type": "transcript_final",
                            "text": full_transcript,
                        })

                        # 保存到数据库
                        await websocket.send_json({"type": "status", "step": "extracting"})
                        db = SessionLocal()
                        try:
                            user = db.query(User).filter(User.id == patient_id).first()
                            duration = 0
                            if recording_start:
                                duration = int((__import__("datetime").datetime.now() - recording_start).total_seconds())

                            call_log = CallLog(
                                patient_id=patient_id,
                                patient_name=user.name if user else "",
                                phone=user.phone if user else "",
                                operator_name=operator_name,
                                call_time=recording_start or __import__("datetime").datetime.now(),
                                duration=duration,
                                status="麦克风录音",
                                remark="浏览器麦克风实时录音",
                            )
                            db.add(call_log)
                            db.flush()

                            session = VoiceCallSession(
                                call_log_id=call_log.id,
                                patient_id=patient_id,
                                plan_id=plan_id,
                                tccc_session_id=f"mic_{call_log.id}",
                                phone=user.phone if user else "",
                                duration=duration,
                                call_status="completed",
                                asr_status="completed",
                                transcript=full_transcript,
                                extraction_status="pending",
                            )
                            db.add(session)
                            db.commit()
                            db.refresh(session)

                            # LLM 提取（同步函数，放到线程池避免阻塞 event loop）
                            extracted = await asyncio.to_thread(_extract_followup_data, full_transcript)
                            session.extracted_data = extracted
                            session.extraction_status = "completed" if extracted else "failed"
                            db.commit()

                            await websocket.send_json({
                                "type": "result",
                                "session_id": session.id,
                                "call_log_id": call_log.id,
                                "transcript": full_transcript,
                                "extracted_data": extracted,
                                "duration": duration,
                            })
                        finally:
                            db.close()

                    break

                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong"})

            elif "bytes" in message:
                # PCM 音频数据
                if asr_session:
                    await asr_session.send_audio(message["bytes"])

    except WebSocketDisconnect:
        logger.info("Realtime ASR client disconnected")
    except Exception as e:
        logger.error(f"Realtime ASR WS error: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        if asr_session:
            await asr_session.close()


@app.websocket("/ws/voice-chat-asr")
async def websocket_voice_chat_asr(websocket: WebSocket, token: str = Query(default=None)):
    """WebSocket端点 - 语音助手轻量 ASR（不含随访提取/数据库记录）

    协议：
    1. 前端连接时传 token 认证
    2. 前端发送 JSON: {"type":"start"}
    3. 前端持续发送 PCM 二进制帧 (16kHz, 16bit, mono)
    4. 后端实时返回 JSON: {"type":"transcript","text":"...","is_final":true/false}
    5. 前端发送 {"type":"end"} 结束 → 返回 {"type":"transcript_final","text":"..."}
    """
    auth_uid = await _ws_authenticate(websocket, token)
    if auth_uid is None:
        return

    await websocket.accept()

    from .services.realtime_asr import RealtimeAsrSession

    asr_session = None

    async def on_asr_result(text: str, is_final: bool, slice_type: int, error: str = None):
        """将腾讯 ASR 结果转发给前端"""
        try:
            if error:
                await websocket.send_json({"type": "error", "message": error})
            else:
                await websocket.send_json({
                    "type": "transcript",
                    "text": text,
                    "is_final": is_final,
                    "slice_type": slice_type,
                })
        except Exception:
            pass

    try:
        while True:
            message = await websocket.receive()

            if "text" in message:
                data = json.loads(message["text"])
                msg_type = data.get("type")

                if msg_type == "start":
                    asr_session = RealtimeAsrSession(on_result=on_asr_result)
                    try:
                        await asr_session.connect()
                        await websocket.send_json({"type": "ready"})
                    except Exception as e:
                        logger.error(f"Voice chat ASR connect failed: {e}")
                        await websocket.send_json({"type": "error", "message": f"ASR 连接失败: {e}"})
                        await websocket.close()
                        return

                elif msg_type == "end":
                    if asr_session:
                        await asr_session.finish()
                        full_transcript = asr_session.full_text.strip()
                        await websocket.send_json({
                            "type": "transcript_final",
                            "text": full_transcript,
                        })
                    break

                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong"})

            elif "bytes" in message:
                if asr_session:
                    await asr_session.send_audio(message["bytes"])

    except WebSocketDisconnect:
        logger.info("Voice chat ASR client disconnected")
    except Exception as e:
        logger.error(f"Voice chat ASR WS error: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        if asr_session:
            await asr_session.close()


@app.websocket("/ws/alerts/{user_id}")
async def websocket_alerts(websocket: WebSocket, user_id: int, token: str = Query(default=None)):
    """WebSocket端点 - 实时预警推送（兼容旧端点）"""
    auth_uid = await _ws_authenticate(websocket, token)
    if auth_uid is None:
        return
    await ws_manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)


@app.websocket("/ws/{user_id}")
async def websocket_unified(websocket: WebSocket, user_id: int, token: str = Query(default=None)):
    """统一WebSocket端点 - 支持所有事件类型推送"""
    auth_uid = await _ws_authenticate(websocket, token)
    if auth_uid is None:
        return
    await ws_manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=os.getenv("DEBUG", "True") == "True"
    )
