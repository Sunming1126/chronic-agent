"""批量消息工具 - 消息发送与模板管理"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def send_batch_message(
        template_name: str,
        channel: str,
        target_disease_type: str = None,
    ) -> str:
        """创建并发送批量消息。channel可选: sms/wechat/app/voice。target_disease_type筛选目标患者。"""
        try:
            from ...models.batch_message import MessageTemplate, BatchMessageJob
            template = db.query(MessageTemplate).filter(MessageTemplate.name.ilike(f"%{template_name}%")).first()
            if not template:
                return json.dumps({"error": f"未找到名为「{template_name}」的模板"}, ensure_ascii=False)
            job = BatchMessageJob(
                name=f"AI发起-{template.name}",
                template_id=template.id,
                channel=channel,
                target_filter={"disease_type": target_disease_type} if target_disease_type else {},
                status="pending",
            )
            db.add(job)
            db.commit()
            return json.dumps({"success": True, "job_id": job.id, "message": f"批量消息任务已创建，ID: {job.id}"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def list_message_templates(channel: str = None) -> str:
        """查询消息模板列表。可按渠道(sms/wechat/app/voice)筛选。"""
        try:
            from ...models.batch_message import MessageTemplate
            query = db.query(MessageTemplate).filter(MessageTemplate.is_active == True)
            if channel:
                query = query.filter(MessageTemplate.channel == channel)
            templates = query.all()
            result = [{"id": t.id, "name": t.name, "channel": t.channel, "type": t.type} for t in templates]
            return json.dumps({"templates": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [send_batch_message, list_message_templates]
