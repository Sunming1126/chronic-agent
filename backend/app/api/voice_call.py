"""语音外呼随访 API — 外呼 + ASR + LLM 提取 + MinIO 录音存储"""

import os
import json
import base64
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

logger = logging.getLogger("voice_call")

from ..database.base import get_db
from ..models.voice_call import VoiceCallSession
from ..models.call_log import CallLog
from ..models.user import User
from ..models.blacklist import Blacklist

router = APIRouter(prefix="/api/voice-call", tags=["语音外呼"])


# ==================== Schemas ====================

class TokenRequest(BaseModel):
    operator_email: str


class CallFinishRequest(BaseModel):
    tccc_session_id: str
    patient_id: int
    plan_id: Optional[int] = None
    task_item_id: Optional[int] = None
    duration: int = 0
    operator_name: Optional[str] = None
    phone: Optional[str] = None


class ExtractRequest(BaseModel):
    session_id: int
    transcript: Optional[str] = None


# ==================== 后台处理 ====================

def _process_recording(session_id: int):
    """后台任务：获取录音 → ASR 转写 → LLM 提取结构化数据"""
    import time
    from ..database.base import SessionLocal

    db = SessionLocal()
    try:
        session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
        if not session:
            return

        # ① 获取录音 URL（重试等待 TCCC 生成录音）
        from ..services.tencent_cloud import tccc_service
        record_url = None
        for attempt in range(5):
            try:
                cdr = tccc_service.get_call_record(session.tccc_session_id)
                if cdr and cdr.get("record_url"):
                    record_url = cdr["record_url"]
                    break
            except Exception:
                pass
            time.sleep(10)

        if not record_url:
            session.call_status = "failed"
            session.asr_status = "failed"
            session.extraction_status = "failed"
            db.commit()
            return

        session.record_url = record_url
        session.call_status = "processing"
        session.asr_status = "pending"
        db.commit()

        # ② 提交 ASR 任务
        from ..services.tencent_cloud import asr_service
        try:
            task_id = asr_service.create_rec_task(record_url)
            session.asr_task_id = task_id
            session.asr_status = "processing"
            db.commit()
        except Exception as e:
            session.asr_status = "failed"
            session.extraction_status = "failed"
            db.commit()
            return

        # ③ 轮询 ASR 结果（最多 5 分钟，每 10s 查一次）
        transcript = None
        for _ in range(30):
            time.sleep(10)
            try:
                result = asr_service.query_task(task_id)
                if result["status"] == "completed":
                    transcript = result["result"]
                    break
                elif result["status"] == "failed":
                    session.asr_status = "failed"
                    session.extraction_status = "failed"
                    db.commit()
                    return
            except Exception:
                pass

        if not transcript:
            session.asr_status = "failed"
            session.extraction_status = "failed"
            db.commit()
            return

        session.transcript = transcript
        session.asr_status = "completed"
        session.extraction_status = "pending"
        db.commit()

        # ④ 调用 LLM 提取结构化数据
        extracted = _extract_followup_data(transcript)
        session.extracted_data = extracted
        session.extraction_status = "completed" if extracted else "failed"
        session.call_status = "completed"
        db.commit()

    except Exception as e:
        try:
            session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
            if session:
                session.call_status = "failed"
                session.extraction_status = "failed"
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


def _extract_followup_data(transcript: str) -> dict | None:
    """使用 LLM 从转写文本中提取结构化随访数据"""
    try:
        from ..core.llm import create_llm
        from ..agent.prompts import FOLLOWUP_EXTRACTION_PROMPT

        llm = create_llm()

        prompt = FOLLOWUP_EXTRACTION_PROMPT.format(transcript=transcript)
        response = llm.invoke(prompt)
        content = response.content.strip()

        # 清理 markdown 代码块标记
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            content = "\n".join(lines)

        return json.loads(content)
    except Exception as e:
        logger.error(f"LLM extraction failed: {e}")
        return None


class IncrementalExtractRequest(BaseModel):
    transcript: str
    previous_data: Optional[dict] = None  # 上次提取的数据（用于增量对比）


@router.post("/extract-incremental")
async def extract_incremental(req: IncrementalExtractRequest):
    """实时增量提取：录音过程中周期性调用，从部分转写文本中提取结构化数据"""
    import asyncio
    if not req.transcript or len(req.transcript.strip()) < 10:
        return {"data": None}

    try:
        extracted = await asyncio.to_thread(_extract_followup_data, req.transcript)
    except Exception as e:
        logger.warning(f"Incremental extraction failed: {e}")
        return {"data": None}

    if not extracted:
        return {"data": None}

    # 标记哪些字段是"新增"的（与上次对比）
    changed_fields = []
    if req.previous_data:
        changed_fields = _diff_extracted(req.previous_data, extracted)
    else:
        # 首次提取，所有非空字段都是新增
        changed_fields = _list_nonempty_fields(extracted)

    return {"data": extracted, "changed_fields": changed_fields}


def _diff_extracted(prev: dict, curr: dict) -> list[str]:
    """对比两次提取结果，返回有变化的字段路径列表"""
    changes = []
    # vital_signs
    for key in ["blood_pressure", "glucose", "weight", "heart_rate"]:
        pv = (prev.get("vital_signs") or {}).get(key, "")
        cv = (curr.get("vital_signs") or {}).get(key, "")
        if cv and cv != pv:
            changes.append(f"vital_signs.{key}")

    # symptoms
    ps = set(prev.get("symptoms") or [])
    cs = set(curr.get("symptoms") or [])
    if cs - ps:
        changes.append("symptoms")

    # lifestyle
    for key in ["smoking", "exercise_freq", "diet_compliance"]:
        pv = (prev.get("lifestyle") or {}).get(key, "")
        cv = (curr.get("lifestyle") or {}).get(key, "")
        if cv and cv != pv:
            changes.append(f"lifestyle.{key}")

    # medication
    for key in ["adherence", "side_effects"]:
        pv = (prev.get("medication_review") or {}).get(key, "")
        cv = (curr.get("medication_review") or {}).get(key, "")
        if cv and cv != pv:
            changes.append(f"medication_review.{key}")

    # assessment
    if curr.get("assessment") and curr.get("assessment") != prev.get("assessment"):
        changes.append("assessment")

    return changes


def _list_nonempty_fields(data: dict) -> list[str]:
    """列出所有非空字段"""
    fields = []
    for key in ["blood_pressure", "glucose", "weight", "heart_rate"]:
        if (data.get("vital_signs") or {}).get(key):
            fields.append(f"vital_signs.{key}")
    if data.get("symptoms"):
        fields.append("symptoms")
    for key in ["smoking", "exercise_freq", "diet_compliance"]:
        v = (data.get("lifestyle") or {}).get(key, "")
        if v and v not in ("no", "moderate", "good"):
            fields.append(f"lifestyle.{key}")
    for key in ["adherence", "side_effects"]:
        v = (data.get("medication_review") or {}).get(key, "")
        if v and v not in ("good", ""):
            fields.append(f"medication_review.{key}")
    if data.get("assessment") and data["assessment"] != "stable":
        fields.append("assessment")
    return fields


# ==================== API 端点 ====================

@router.post("/token")
def get_sdk_token(req: TokenRequest):
    """获取 TCCC WebSDK 登录 Token"""
    from ..services.tencent_cloud import tccc_service
    try:
        result = tccc_service.create_sdk_login_token(req.operator_email)
        return {"data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取 SDK Token 失败: {str(e)}")


@router.post("/finish")
def call_finished(
    req: CallFinishRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """通话结束回调 → 创建会话记录 + 触发后台处理"""
    # 查患者信息
    user = db.query(User).filter(User.id == req.patient_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    # 黑名单检查
    blacklisted = db.query(Blacklist.id).filter(
        Blacklist.patient_id == req.patient_id,
        Blacklist.is_active == True,
        Blacklist.type.in_(["death", "no_contact", "refusal"]),
    ).first()
    if blacklisted:
        raise HTTPException(status_code=403, detail="该患者在黑名单中，不可进行外呼")

    phone = req.phone or user.phone or ""

    # 创建 CallLog（兼容现有通话记录）
    call_log = CallLog(
        patient_id=req.patient_id,
        patient_name=user.name,
        phone=phone,
        operator_name=req.operator_name,
        task_item_id=req.task_item_id,
        call_time=datetime.now(),
        duration=req.duration,
        status="已接通",
        remark="语音外呼随访",
    )
    db.add(call_log)
    db.flush()

    # 创建 VoiceCallSession
    session = VoiceCallSession(
        call_log_id=call_log.id,
        patient_id=req.patient_id,
        plan_id=req.plan_id,
        tccc_session_id=req.tccc_session_id,
        phone=phone,
        duration=req.duration,
        call_status="ended",
        asr_status="pending",
        extraction_status="pending",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # 触发后台处理
    background_tasks.add_task(_process_recording, session.id)

    return {
        "data": {
            "session_id": session.id,
            "call_log_id": call_log.id,
            "message": "通话记录已创建，正在处理录音...",
        }
    }


@router.get("/status/{session_id}")
def get_status(session_id: int, db: Session = Depends(get_db)):
    """轮询处理状态"""
    session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "data": {
            "id": session.id,
            "call_status": session.call_status,
            "asr_status": session.asr_status,
            "extraction_status": session.extraction_status,
            "transcript": session.transcript,
            "extracted_data": session.extracted_data,
            "duration": session.duration,
            "record_url": session.record_url,
        }
    }


@router.post("/extract")
def manual_extract(req: ExtractRequest, db: Session = Depends(get_db)):
    """手动触发 LLM 提取（支持编辑后的转写文本重新提取）"""
    session = db.query(VoiceCallSession).filter(VoiceCallSession.id == req.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    transcript = req.transcript or session.transcript
    if not transcript:
        raise HTTPException(status_code=400, detail="无转写文本可提取")

    # 如果传入了新的转写文本，更新记录
    if req.transcript:
        session.transcript = req.transcript

    session.extraction_status = "pending"
    db.commit()

    extracted = _extract_followup_data(transcript)
    session.extracted_data = extracted
    session.extraction_status = "completed" if extracted else "failed"
    db.commit()

    return {
        "data": {
            "extracted_data": session.extracted_data,
            "extraction_status": session.extraction_status,
        }
    }


# ==================== 音频文件上传测试 ====================

def _process_uploaded_audio(session_id: int, audio_b64: str):
    """后台任务：上传的音频 base64 → ASR 转写 → LLM 提取"""
    import time
    from ..database.base import SessionLocal

    db = SessionLocal()
    try:
        session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
        if not session:
            return

        # ① 提交 ASR（Data 模式）
        from ..services.tencent_cloud import asr_service
        try:
            task_id = asr_service.create_rec_task(audio_data=audio_b64)
            session.asr_task_id = task_id
            session.asr_status = "processing"
            db.commit()
            logger.info(f"[upload] ASR task created: {task_id}")
        except Exception as e:
            logger.error(f"[upload] ASR submit failed: {e}")
            session.asr_status = "failed"
            session.extraction_status = "failed"
            db.commit()
            return

        # ② 轮询 ASR 结果
        transcript = None
        for _ in range(30):
            time.sleep(10)
            try:
                result = asr_service.query_task(task_id)
                if result["status"] == "completed":
                    transcript = result["result"]
                    break
                elif result["status"] == "failed":
                    logger.error(f"[upload] ASR failed: {result.get('error_msg')}")
                    session.asr_status = "failed"
                    session.extraction_status = "failed"
                    db.commit()
                    return
            except Exception:
                pass

        if not transcript:
            session.asr_status = "failed"
            session.extraction_status = "failed"
            db.commit()
            return

        session.transcript = transcript
        session.asr_status = "completed"
        session.extraction_status = "pending"
        db.commit()
        logger.info(f"[upload] ASR done, transcript len={len(transcript)}")

        # ③ LLM 提取
        extracted = _extract_followup_data(transcript)
        session.extracted_data = extracted
        session.extraction_status = "completed" if extracted else "failed"
        session.call_status = "completed"
        db.commit()
        logger.info(f"[upload] extraction done, status={session.extraction_status}")

    except Exception as e:
        logger.error(f"[upload] process error: {e}")
        try:
            session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
            if session:
                session.call_status = "failed"
                session.extraction_status = "failed"
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.post("/upload-audio")
async def upload_audio(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    patient_id: int = Form(...),
    plan_id: Optional[int] = Form(None),
    operator_name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """上传音频文件 → ASR 转写 → LLM 提取（用于测试，无需外呼权限）"""
    # 黑名单检查
    blacklisted = db.query(Blacklist.id).filter(
        Blacklist.patient_id == patient_id,
        Blacklist.is_active == True,
        Blacklist.type.in_(["death", "no_contact", "refusal"]),
    ).first()
    if blacklisted:
        raise HTTPException(status_code=403, detail="该患者在黑名单中，不可进行外呼")

    # 校验文件类型
    allowed = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".amr", ".wma")
    filename = (file.filename or "").lower()
    if not any(filename.endswith(ext) for ext in allowed):
        raise HTTPException(status_code=400, detail=f"不支持的音频格式，请上传: {', '.join(allowed)}")

    # 读取并编码 base64
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:  # 50MB 限制
        raise HTTPException(status_code=400, detail="文件过大，最大 50MB")
    audio_b64 = base64.b64encode(content).decode("utf-8")

    # 保存原始文件到 MinIO
    ext = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    minio_object_name = None
    try:
        from ..services.minio_storage import upload_audio as minio_upload
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        minio_object_name = f"recordings/{patient_id}/upload_{ts}{ext}"
        content_type_map = {
            ".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
            ".flac": "audio/flac", ".ogg": "audio/ogg", ".amr": "audio/amr",
            ".wma": "audio/x-ms-wma",
        }
        minio_upload(minio_object_name, content, content_type_map.get(ext.lower(), "audio/octet-stream"))
    except Exception as e:
        logger.warning(f"MinIO upload failed for uploaded audio: {e}")
        minio_object_name = None

    # 查患者
    user = db.query(User).filter(User.id == patient_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="患者不存在")

    # 创建 CallLog
    call_log = CallLog(
        patient_id=patient_id,
        patient_name=user.name,
        phone=user.phone or "",
        operator_name=operator_name,
        call_time=datetime.now(),
        duration=0,
        status="音频上传",
        remark=f"上传音频文件: {file.filename}",
    )
    db.add(call_log)
    db.flush()

    # 创建 VoiceCallSession
    session = VoiceCallSession(
        call_log_id=call_log.id,
        patient_id=patient_id,
        plan_id=plan_id,
        tccc_session_id=f"upload_{call_log.id}",
        phone=user.phone or "",
        duration=0,
        call_status="processing",
        asr_status="pending",
        extraction_status="pending",
        record_url=minio_object_name,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # 后台处理
    background_tasks.add_task(_process_uploaded_audio, session.id, audio_b64)

    return {
        "data": {
            "session_id": session.id,
            "call_log_id": call_log.id,
            "message": "音频已上传，正在进行语音识别...",
        }
    }


# ==================== 录音文件上传（麦克风录音） ====================

@router.post("/upload-recording")
async def upload_recording(
    file: UploadFile = File(...),
    session_id: int = Form(...),
    db: Session = Depends(get_db),
):
    """上传麦克风录音文件到 MinIO，更新 VoiceCallSession.record_url"""
    session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件过大，最大 50MB")

    ext = os.path.splitext(file.filename or "recording.webm")[1] or ".webm"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    object_name = f"recordings/{session.patient_id}/{session_id}_{ts}{ext}"

    try:
        from ..services.minio_storage import upload_audio as minio_upload
        content_type = file.content_type or "audio/webm"
        minio_upload(object_name, content, content_type)
    except Exception as e:
        logger.error(f"MinIO upload failed for recording: {e}")
        raise HTTPException(status_code=500, detail=f"录音文件保存失败: {e}")

    session.record_url = object_name
    db.commit()

    return {"data": {"object_name": object_name, "message": "录音文件已保存"}}


# ==================== 音频播放 ====================

# ==================== 音频播放（独立 router，通过 query param 认证） ====================

audio_router = APIRouter(prefix="/api/voice-call", tags=["语音外呼-音频"])


@audio_router.get("/audio/{session_id}")
def get_audio(session_id: int, token: str = None, db: Session = Depends(get_db)):
    """流式返回录音文件，支持浏览器 <audio> 标签播放（token 通过 query param 传递）"""
    # 手动验证 token
    from ..core.security import decode_access_token
    if not token:
        raise HTTPException(status_code=401, detail="缺少认证 token")
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="token 无效或已过期")

    session = db.query(VoiceCallSession).filter(VoiceCallSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if not session.record_url:
        raise HTTPException(status_code=404, detail="该会话无录音文件")

    # 判断是否为 MinIO 内部对象路径（不以 http 开头）
    if session.record_url.startswith("http"):
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=session.record_url)

    # MinIO 对象流式返回
    try:
        from ..services.minio_storage import get_audio_stream
        response = get_audio_stream(session.record_url)

        ext = os.path.splitext(session.record_url)[1].lower()
        ct_map = {
            ".webm": "audio/webm", ".wav": "audio/wav", ".mp3": "audio/mpeg",
            ".m4a": "audio/mp4", ".flac": "audio/flac", ".ogg": "audio/ogg",
        }
        content_type = ct_map.get(ext, "audio/octet-stream")

        return StreamingResponse(
            response,
            media_type=content_type,
            headers={"Content-Disposition": f"inline; filename=recording{ext}"},
        )
    except Exception as e:
        logger.error(f"MinIO get audio failed: {e}")
        raise HTTPException(status_code=500, detail=f"获取录音文件失败: {e}")
