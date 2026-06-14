"""MinIO 对象存储服务 — 录音文件持久化"""

import os
import io
import logging
from minio import Minio

logger = logging.getLogger("minio_storage")

_client: Minio | None = None

BUCKET = os.getenv("MINIO_BUCKET", "gemr")


def get_minio_client() -> Minio:
    global _client
    if not _client:
        endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
        _client = Minio(
            endpoint=endpoint,
            access_key=os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
            secret_key=os.getenv("MINIO_SECRET_KEY", "minioadmin"),
            secure=False,
        )
        # 确保 bucket 存在
        if not _client.bucket_exists(BUCKET):
            _client.make_bucket(BUCKET)
            logger.info(f"Created MinIO bucket: {BUCKET}")
    return _client


def upload_audio(object_name: str, data: bytes, content_type: str = "audio/webm") -> str:
    """上传音频文件到 MinIO，返回对象路径"""
    client = get_minio_client()
    client.put_object(BUCKET, object_name, io.BytesIO(data), len(data), content_type)
    logger.info(f"Uploaded audio to MinIO: {object_name} ({len(data)} bytes)")
    return object_name


def get_audio_stream(object_name: str):
    """获取音频文件流"""
    client = get_minio_client()
    return client.get_object(BUCKET, object_name)
