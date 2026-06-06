"""腾讯云 TCCC 外呼 + ASR 语音识别服务封装"""

import os
import json
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.ccc.v20200210 import ccc_client, models as ccc_models
from tencentcloud.asr.v20190614 import asr_client, models as asr_models


def _get_credential():
    """使用 TCCC 专用密钥（与 OCR 密钥隔离）"""
    return credential.Credential(
        os.getenv("TCCC_SECRET_ID", os.getenv("TENCENT_SECRET_ID", "")),
        os.getenv("TCCC_SECRET_KEY", os.getenv("TENCENT_SECRET_KEY", "")),
    )


class TcccService:
    """腾讯云联络中心 (TCCC) 服务"""

    def __init__(self):
        self.sdk_app_id = int(os.getenv("TCCC_SDK_APP_ID", "0"))
        self.region = os.getenv("TCCC_REGION", "ap-guangzhou")

    def _get_client(self):
        return ccc_client.CccClient(_get_credential(), self.region)

    def create_sdk_login_token(self, seat_user_id: str) -> dict:
        """获取 WebSDK 登录 Token

        Args:
            seat_user_id: 坐席邮箱（TCCC 坐席账号）

        Returns:
            {"token": "...", "expired_time": 1234567890}
        """
        client = self._get_client()
        req = ccc_models.CreateSDKLoginTokenRequest()
        req.SdkAppId = self.sdk_app_id
        req.SeatUserId = seat_user_id
        resp = client.CreateSDKLoginToken(req)
        return {
            "token": resp.Token,
            "expired_time": resp.ExpiredTime,
        }

    def get_call_record(self, session_id: str) -> dict | None:
        """通过会话 ID 获取通话记录（含录音 URL）

        Args:
            session_id: TCCC 会话 ID

        Returns:
            {"record_url": "...", "duration": 123, ...} 或 None（未找到）
        """
        client = self._get_client()
        req = ccc_models.DescribeTelCdrRequest()
        req.SdkAppId = self.sdk_app_id
        req.SessionId = session_id
        # 查最近24h
        import time
        now = int(time.time())
        req.StartTimeStamp = now - 86400
        req.EndTimeStamp = now
        req.Limit = 1

        resp = client.DescribeTelCdr(req)
        if resp.TelCdrs and len(resp.TelCdrs) > 0:
            cdr = resp.TelCdrs[0]
            return {
                "record_url": getattr(cdr, "RecordURL", None) or getattr(cdr, "CustomRecordURL", None),
                "duration": getattr(cdr, "Duration", 0),
                "callee": getattr(cdr, "Callee", ""),
                "caller": getattr(cdr, "Caller", ""),
            }
        return None


class AsrService:
    """腾讯云语音识别 (ASR) 服务"""

    def __init__(self):
        self.region = os.getenv("ASR_REGION", "ap-guangzhou")

    def _get_client(self):
        return asr_client.AsrClient(_get_credential(), self.region)

    def create_rec_task(self, audio_url: str = None, audio_data: str = None) -> str:
        """提交录音识别任务

        Args:
            audio_url: 录音文件 URL（SourceType=0）
            audio_data: 音频 base64 数据（SourceType=1）

        Returns:
            task_id: ASR 任务 ID
        """
        client = self._get_client()
        req = asr_models.CreateRecTaskRequest()
        req.EngineModelType = "16k_zh"
        req.ChannelNum = 1
        req.ResTextFormat = 0  # 带标点
        req.SpeakerDiarization = 1  # 开启说话人分离
        req.SpeakerNumber = 2  # 医生 + 患者
        req.FilterDirty = 0
        req.FilterModal = 0

        if audio_data:
            req.SourceType = 1  # Data 模式
            req.Data = audio_data
            req.DataLen = len(audio_data)
        else:
            req.SourceType = 0  # URL 模式
            req.Url = audio_url

        resp = client.CreateRecTask(req)
        return str(resp.Data.TaskId)

    def query_task(self, task_id: str) -> dict:
        """查询识别结果

        Args:
            task_id: ASR 任务 ID

        Returns:
            {"status": "processing"|"completed"|"failed", "result": "转写文本"}
        """
        client = self._get_client()
        req = asr_models.DescribeTaskStatusRequest()
        req.TaskId = int(task_id)

        resp = client.DescribeTaskStatus(req)
        data = resp.Data

        status_map = {0: "processing", 1: "processing", 2: "completed", 3: "failed"}
        status = status_map.get(data.Status, "processing")

        result = ""
        if status == "completed" and data.Result:
            result = data.Result

        return {
            "status": status,
            "result": result,
            "error_msg": getattr(data, "ErrorMsg", ""),
        }


# 单例
tccc_service = TcccService()
asr_service = AsrService()
