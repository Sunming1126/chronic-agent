"""聊天API路由

核心改进：
1. 严格分离 operator_id（医生）和 patient_id（患者）
2. 会话级患者状态持久化（ChatSessionState）
3. 工具返回新患者时自动更新会话状态
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict, AsyncGenerator
import json
import asyncio
import logging
import time
import re

from ..database import get_db
from ..agent import ChronicDiseaseAgent
from ..agent.fast_path import try_fast_path
from ..agent.tools._navigation_map import resolve_nav_suggestions
from ..models.agent_audit import AgentToolCall, AgentAuditLog
from ..models.chat_session_state import ChatSessionState
from ..models.auth import SysUser
from ..core.deps import get_current_user

logger = logging.getLogger("chat")

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str
    user_id: Optional[int] = None  # 登录用户ID（用于chat_history归属）
    patient_id: Optional[int] = None  # 当前患者ID（用于Agent患者上下文，可选）
    session_id: Optional[str] = None
    role: Optional[str] = None  # doctor/nutritionist/health_manager
    voice_mode: Optional[bool] = False  # 语音模式：回复简洁口语化


class ChatResponse(BaseModel):
    """聊天响应"""
    response: str
    tool_calls: List[Dict] = []
    session_id: str
    patient_id: Optional[int] = None  # 返回当前会话绑定的患者ID，供前端同步


# ──────────────────────────────────────────────
#  会话状态管理
# ──────────────────────────────────────────────

def _get_or_create_session_state(
    db: Session, session_id: str, operator_id: int, patient_id: Optional[int] = None
) -> ChatSessionState:
    """获取或创建会话状态"""
    state = db.query(ChatSessionState).filter(
        ChatSessionState.session_id == session_id
    ).first()

    if not state:
        state = ChatSessionState(
            session_id=session_id,
            operator_id=operator_id,
            patient_id=patient_id,
        )
        db.add(state)
        db.commit()
        db.refresh(state)
        logger.info("[SessionState] 新建 session=%s operator=%d patient=%s", session_id, operator_id, patient_id)
    return state


def _resolve_patient_id(
    db: Session,
    session_state: ChatSessionState,
    request_patient_id: Optional[int],
) -> Optional[int]:
    """解析最终的 patient_id，优先级：
    1. 前端本次请求显式传入的 patient_id（用户在UI上切换了患者）
    2. 会话状态中记录的 patient_id（上一轮工具发现/创建的患者）
    3. None（未选择患者，Agent 需要通过对话确认）
    """
    if request_patient_id:
        # 前端显式传了 patient_id，可能是用户在UI上切换了患者
        if session_state.patient_id != request_patient_id:
            session_state.patient_id = request_patient_id
            # 查询患者姓名
            from ..models.user import User
            user = db.query(User).filter(User.id == request_patient_id).first()
            session_state.patient_name = user.name if user else None
            db.commit()
            logger.info("[SessionState] 前端切换患者 → patient_id=%d name=%s", request_patient_id, session_state.patient_name)
        return request_patient_id

    if session_state.patient_id:
        return session_state.patient_id

    return None


def _extract_patient_id_from_tool_outputs(tool_calls: List[Dict]) -> Optional[int]:
    """从工具返回值中提取 patient_id（当工具发现/创建了新患者时）

    检查两个位置：
    1. 顶层 data.patient_id — manage_encounter / get_patient_profile 等
    2. data.params.patient_id — navigate_to_page 返回的导航指令
    """
    for tc in tool_calls:
        output = tc.get("output", "")
        if not isinstance(output, str):
            continue
        try:
            data = json.loads(output)
            if isinstance(data, dict):
                # 优先顶层
                pid = data.get("patient_id")
                if pid and isinstance(pid, int):
                    return pid
                # 其次从 params 中提取（navigate_to_page 场景）
                params = data.get("params")
                if isinstance(params, dict):
                    pid = params.get("patient_id")
                    if pid and isinstance(pid, (int, float)):
                        return int(pid)
        except (json.JSONDecodeError, TypeError):
            pass
    return None


def _extract_patient_name_from_tool_outputs(tool_calls: List[Dict]) -> Optional[str]:
    """从工具返回值中提取患者姓名"""
    for tc in tool_calls:
        output = tc.get("output", "")
        if not isinstance(output, str):
            continue
        try:
            data = json.loads(output)
            if isinstance(data, dict):
                msg = data.get("message", "")
                # 匹配 "患者「王大明」(ID:943)" 模式
                m = re.search(r'[「"]([\u4e00-\u9fff]{2,4})[」"]', msg)
                if m:
                    return m.group(1)
                # 从 navigate_to_page 返回的 params.patient_id 反查姓名
                # 此处不查 DB，由 _update_session_patient 中处理
        except (json.JSONDecodeError, TypeError):
            pass
    return None


def _update_session_patient(
    db: Session,
    session_state: ChatSessionState,
    tool_calls: List[Dict],
):
    """工具执行完毕后，检查是否需要更新会话中的患者"""
    new_patient_id = _extract_patient_id_from_tool_outputs(tool_calls)
    if new_patient_id and new_patient_id != session_state.patient_id:
        old_pid = session_state.patient_id
        session_state.patient_id = new_patient_id
        # 先尝试从工具输出提取姓名
        name = _extract_patient_name_from_tool_outputs(tool_calls)
        if not name:
            # 从 DB 反查姓名
            from ..models.user import User
            user = db.query(User).filter(User.id == new_patient_id).first()
            name = user.name if user else None
        session_state.patient_name = name
        db.commit()
        logger.info(
            "[SessionState] 工具更新患者 %s → %d (%s)",
            old_pid, new_patient_id, session_state.patient_name,
        )


def _update_session_collected_params(
    db: Session,
    session_state: ChatSessionState,
    tool_calls: List[Dict],
):
    """从工具输出中提取 __form__ 的 collected 参数，保存到会话状态；
    如果工具成功（无 __form__），则清除之前暂存的参数。"""
    for tc in tool_calls:
        output = tc.get("output", "")
        if not isinstance(output, str):
            continue
        try:
            data = json.loads(output)
            if not isinstance(data, dict):
                continue

            if data.get("__form__"):
                # 工具返回了表单，暂存已收集的参数
                collected = data.get("collected", {})
                confirm_action = data.get("confirm_action", tc.get("tool", ""))
                session_state.pending_action = confirm_action
                session_state.collected_params = collected
                db.commit()
                logger.info(
                    "[SessionState] 保存表单参数 action=%s collected=%s",
                    confirm_action, list(collected.keys()),
                )
                return  # 表单场景，不清除

            if data.get("success"):
                # 工具执行成功，清除暂存参数
                if session_state.pending_action:
                    logger.info("[SessionState] 工具成功，清除暂存参数 action=%s", session_state.pending_action)
                    session_state.pending_action = None
                    session_state.collected_params = None
                    db.commit()
                return

        except (json.JSONDecodeError, TypeError):
            pass


# ──────────────────────────────────────────────
#  API 路由
# ──────────────────────────────────────────────

@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db), current_user: SysUser = Depends(get_current_user)):
    """与AI智能体对话（非流式）"""
    try:
        operator_id = request.user_id or current_user.id
        session_id = request.session_id or f"session_{int(time.time())}_{operator_id}"

        # 解析会话状态和患者ID
        session_state = _get_or_create_session_state(db, session_id, operator_id, request.patient_id)
        patient_id = _resolve_patient_id(db, session_state, request.patient_id)

        logger.info(
            "[Chat] 非流式请求 operator=%d patient=%s session=%s msg=%s",
            operator_id, patient_id, session_id, request.message[:80],
        )

        # 快捷路径检测
        fast = try_fast_path(request.message, db, patient_id or operator_id)
        if fast.matched:
            from ..agent.memory import AgentMemory
            memory = AgentMemory(db, operator_id=operator_id, session_id=session_id, patient_id=patient_id)
            memory.add_message("user", request.message)
            memory.add_message("assistant", fast.response, fast.tool_calls)
            _update_session_patient(db, session_state, fast.tool_calls)
            return ChatResponse(
                response=fast.response,
                tool_calls=fast.tool_calls,
                session_id=memory.session_id,
                patient_id=session_state.patient_id,
            )

        # 创建Agent实例
        agent = ChronicDiseaseAgent(
            db=db,
            operator_id=operator_id,
            patient_id=patient_id,
            session_id=session_id,
            role=request.role,
            message=request.message,
            pending_action=session_state.pending_action,
            collected_params=session_state.collected_params,
        )

        result = await agent.chat(request.message)

        # 更新会话患者状态和已收集参数
        tc_list = result.get("tool_calls", [])
        _update_session_patient(db, session_state, tc_list)
        _update_session_collected_params(db, session_state, tc_list)

        return ChatResponse(
            response=result["response"],
            tool_calls=result.get("tool_calls", []),
            session_id=result["session_id"],
            patient_id=session_state.patient_id,
        )

    except Exception as e:
        logger.error("[Chat] 非流式请求异常: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(request: ChatRequest, db: Session = Depends(get_db), current_user: SysUser = Depends(get_current_user)):
    """与AI智能体对话（真正的流式返回）"""
    operator_id = request.user_id or current_user.id
    session_id = request.session_id or f"session_{int(time.time())}_{operator_id}"

    # 解析会话状态和患者ID（在 generate 之外，确保在请求线程中完成）
    session_state = _get_or_create_session_state(db, session_id, operator_id, request.patient_id)
    patient_id = _resolve_patient_id(db, session_state, request.patient_id)

    logger.info(
        "[Stream] 请求 operator=%d patient=%s session=%s role=%s msg='%s'",
        operator_id, patient_id, session_id, request.role, request.message[:80],
    )

    async def generate() -> AsyncGenerator[str, None]:
        try:
            from langchain.callbacks.base import AsyncCallbackHandler
            from langchain.schema import LLMResult

            # ---- 快捷路径：跳过 LLM，直接执行 ----
            fast = try_fast_path(request.message, db, patient_id or operator_id)
            if fast.matched:
                from ..agent.memory import AgentMemory
                memory = AgentMemory(db, operator_id=operator_id, session_id=session_id, patient_id=patient_id)
                memory.add_message("user", request.message)

                logger.info("[Stream][FastPath] 命中快捷路径 session=%s resp=%s", session_id, fast.response[:60])
                yield f"data: {json.dumps({'type': 'start', 'session_id': session_id})}\n\n"

                for tc in fast.tool_calls:
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tc['tool']})}\n\n"
                    yield f"data: {json.dumps({'type': 'tool', 'data': tc})}\n\n"

                if fast.navigation:
                    yield f"data: {json.dumps({'type': 'navigation', 'data': fast.navigation})}\n\n"

                yield f"data: {json.dumps({'type': 'content', 'data': fast.response})}\n\n"
                memory.add_message("assistant", fast.response, fast.tool_calls)

                # 更新会话患者状态
                _update_session_patient(db, session_state, fast.tool_calls)

                yield f"data: {json.dumps({'type': 'done', 'session_id': session_id, 'tool_calls': fast.tool_calls, 'patient_id': session_state.patient_id})}\n\n"
                return

            # 创建Agent实例（注入会话暂存的已收集参数，防止LLM跨轮丢失）
            agent = ChronicDiseaseAgent(
                db=db,
                operator_id=operator_id,
                patient_id=patient_id,
                session_id=session_id,
                role=request.role,
                message=request.message,
                voice_mode=request.voice_mode or False,
                pending_action=session_state.pending_action,
                collected_params=session_state.collected_params,
            )

            # 保存用户消息
            agent.memory.add_message("user", request.message)

            # 发送开始事件
            logger.info("[Stream] session_id=%s 开始流式处理", agent.memory.session_id)
            yield f"data: {json.dumps({'type': 'start', 'session_id': agent.memory.session_id})}\n\n"

            # 获取对话历史
            chat_history = agent.memory.format_for_llm()

            # 审计日志：记录意图路由结果
            try:
                intent = agent.__dict__.get("_intent_result")
                if intent:
                    db.add(AgentAuditLog(
                        session_id=agent.memory.session_id, user_id=operator_id,
                        stage="intent_route",
                        detail={"groups": intent.groups, "confidence": intent.confidence, "fallback": intent.fallback},
                    ))
                    db.commit()
            except Exception:
                pass

            # 调用Agent（使用流式回调）
            full_response = ""
            tool_calls = []
            _tool_start_times = {}

            async for event in agent.agent_executor.astream_events(
                {
                    "input": request.message,
                    "chat_history": chat_history
                },
                version="v1"
            ):
                kind = event["event"]

                if kind == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    _tool_start_times[tool_name] = time.time()
                    logger.info("[Stream] 工具调用开始: %s", tool_name)
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name})}\n\n"

                elif kind == "on_tool_end":
                    tool_output_raw = event.get("data", {}).get("output", "")
                    tool_output_full = str(tool_output_raw)
                    tool_output_summary = tool_output_full[:200]
                    tool_name = event.get("name", "unknown")
                    tool_call = {
                        "tool": tool_name,
                        "output": tool_output_full
                    }
                    tool_calls.append(tool_call)
                    logger.info("[Stream] 工具调用结束: %s output=%s", tool_call["tool"], tool_output_summary[:100])
                    yield f"data: {json.dumps({'type': 'tool', 'data': tool_call})}\n\n"

                    # 记录工具调用统计
                    try:
                        start_t = _tool_start_times.pop(tool_name, None)
                        duration_ms = int((time.time() - start_t) * 1000) if start_t else 0
                        is_error = '"error"' in tool_output_summary
                        db.add(AgentToolCall(
                            tool_name=tool_name, user_id=operator_id,
                            session_id=agent.memory.session_id,
                            output_summary=tool_output_full[:500],
                            success=not is_error,
                            error_message=tool_output_full[:500] if is_error else None,
                            duration_ms=duration_ms,
                        ))
                        db.commit()
                    except Exception:
                        pass

                    # 保存/清除表单已收集参数
                    _update_session_collected_params(db, session_state, [tool_call])

                    # 检测导航指令
                    if '"__navigation__"' in tool_output_full:
                        try:
                            nav_data = json.loads(tool_output_raw) if isinstance(tool_output_raw, str) else tool_output_raw
                            if isinstance(nav_data, dict) and nav_data.get("__navigation__"):
                                if "suggestions" not in nav_data:
                                    nav_data["suggestions"] = resolve_nav_suggestions(nav_data.get("path", ""))
                                logger.info("[Stream] 发送navigation事件: path=%s title=%s", nav_data.get("path"), nav_data.get("title"))
                                yield f"data: {json.dumps({'type': 'navigation', 'data': nav_data})}\n\n"
                        except (json.JSONDecodeError, TypeError) as e:
                            logger.error("[Stream] 解析导航数据失败: %s", e)

                elif kind == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content"):
                        if getattr(chunk, "tool_call_chunks", None):
                            continue
                        if getattr(chunk, "tool_calls", None):
                            continue
                        if getattr(chunk, "additional_kwargs", {}).get("tool_calls"):
                            continue
                        token = chunk.content
                        if token:
                            full_response += token
                            yield f"data: {json.dumps({'type': 'content', 'data': token})}\n\n"

            # 保存Agent响应到记忆
            agent.memory.add_message("assistant", full_response, tool_calls)

            # ── 核心：从工具输出中提取 patient_id，更新会话状态 ──
            # (collected_params 已在 on_tool_end 中逐个处理)
            _update_session_patient(db, session_state, tool_calls)

            logger.info(
                "[Stream] 完成 session=%s patient=%s tools=%d resp_len=%d",
                agent.memory.session_id, session_state.patient_id, len(tool_calls), len(full_response),
            )

            yield f"data: {json.dumps({'type': 'done', 'session_id': agent.memory.session_id, 'tool_calls': tool_calls, 'patient_id': session_state.patient_id})}\n\n"

        except Exception as e:
            logger.error("[Stream] 异常: %s", e, exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'message': '抱歉，我遇到了一些技术问题。请稍后再试。'})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/history/{user_id}")
def get_chat_history(
    user_id: int,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取对话历史"""
    try:
        logger.info("[History] 获取历史 user_id=%s session=%s", user_id, session_id)
        from ..agent.memory import AgentMemory
        memory = AgentMemory(db, operator_id=user_id, session_id=session_id)
        history = memory.get_conversation_history()
        logger.info("[History] 返回 %d 条记录", len(history))
        return {"history": history}
    except Exception as e:
        logger.error("[History] 获取失败: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/history/{user_id}")
def clear_chat_history(
    user_id: int,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """清除对话历史"""
    try:
        agent = ChronicDiseaseAgent(db, operator_id=user_id, session_id=session_id)
        agent.clear_conversation()
        return {"message": "对话历史已清除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{user_id}")
def get_chat_sessions(user_id: int, db: Session = Depends(get_db)):
    """获取用户的所有会话列表"""
    try:
        from ..models import ChatHistory
        from sqlalchemy import func, desc

        sessions = db.query(
            ChatHistory.session_id,
            func.max(ChatHistory.created_at).label('last_message_time'),
            func.count(ChatHistory.id).label('message_count')
        ).filter(
            ChatHistory.user_id == user_id,
            ChatHistory.session_id.isnot(None)
        ).group_by(
            ChatHistory.session_id
        ).order_by(
            desc('last_message_time')
        ).all()

        result = []
        for session in sessions:
            first_msg = db.query(ChatHistory).filter(
                ChatHistory.user_id == user_id,
                ChatHistory.session_id == session.session_id,
                ChatHistory.role == 'user'
            ).order_by(ChatHistory.created_at).first()

            # 查询会话状态中的患者信息
            state = db.query(ChatSessionState).filter(
                ChatSessionState.session_id == session.session_id
            ).first()

            result.append({
                'session_id': session.session_id,
                'title': first_msg.content[:30] + '...' if first_msg and len(first_msg.content) > 30 else (first_msg.content if first_msg else '新对话'),
                'last_message_time': session.last_message_time.isoformat(),
                'message_count': session.message_count,
                'patient_id': state.patient_id if state else None,
                'patient_name': state.patient_name if state else None,
            })

        return {'sessions': result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/session-state/{session_id}")
def get_session_state(session_id: str, db: Session = Depends(get_db)):
    """获取会话状态（前端可用于恢复患者上下文）"""
    state = db.query(ChatSessionState).filter(
        ChatSessionState.session_id == session_id
    ).first()
    if not state:
        return {"patient_id": None, "patient_name": None}
    return {
        "patient_id": state.patient_id,
        "patient_name": state.patient_name,
        "pending_action": state.pending_action,
    }
