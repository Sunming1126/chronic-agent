"""预警引擎 - 健康数据写入后自动检查是否触发预警"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List, Dict
from ..models.alert import Alert, AlertRule
from .event_bus import event_bus, EVENT_ALERT_CREATED

DEFAULT_RULES = [
    {"metric_type": "blood_glucose", "condition": "gt", "threshold_value": 16.7, "severity": "emergency"},
    {"metric_type": "blood_glucose", "condition": "lt", "threshold_value": 3.0, "severity": "emergency"},
    {"metric_type": "blood_glucose", "condition": "gt", "threshold_value": 10.0, "severity": "warning"},
    {"metric_type": "blood_pressure_systolic", "condition": "gt", "threshold_value": 180, "severity": "emergency"},
    {"metric_type": "blood_pressure_systolic", "condition": "gt", "threshold_value": 140, "severity": "warning"},
]

ALERT_TEMPLATES = {
    ("blood_glucose", "gt", "emergency"): {"type": "blood_glucose_high", "title": "血糖严重偏高", "message": "血糖值{value} mmol/L，超过危急值{threshold} mmol/L，请立即就医！"},
    ("blood_glucose", "lt", "emergency"): {"type": "blood_glucose_low", "title": "低血糖危急", "message": "血糖值{value} mmol/L，低于危急值{threshold} mmol/L，请立即补充糖分并就医！"},
    ("blood_glucose", "gt", "warning"): {"type": "blood_glucose_high", "title": "血糖偏高预警", "message": "血糖值{value} mmol/L，超过预警值{threshold} mmol/L，请注意饮食控制。"},
    ("blood_pressure_systolic", "gt", "emergency"): {"type": "blood_pressure_high", "title": "血压严重偏高", "message": "收缩压{value} mmHg，超过危急值{threshold} mmHg，请立即就医！"},
    ("blood_pressure_systolic", "gt", "warning"): {"type": "blood_pressure_high", "title": "血压偏高预警", "message": "收缩压{value} mmHg，超过预警值{threshold} mmHg，请注意休息和用药。"},
}

def _match_condition(value: float, condition: str, threshold: float) -> bool:
    if condition == "gt": return value > threshold
    elif condition == "lt": return value < threshold
    elif condition == "gte": return value >= threshold
    elif condition == "lte": return value <= threshold
    return False

def _get_rules(db: Session, user_id: int, metric_type: str) -> List[Dict]:
    rules = db.query(AlertRule).filter(
        and_(AlertRule.metric_type == metric_type, AlertRule.is_active == True,
             (AlertRule.user_id == user_id) | (AlertRule.user_id == None))
    ).all()
    if rules:
        return [{"metric_type": r.metric_type, "condition": r.condition,
                 "threshold_value": r.threshold_value, "severity": r.severity} for r in rules]
    return [r for r in DEFAULT_RULES if r["metric_type"] == metric_type]

def check_and_create_alerts(db: Session, user_id: int, metric_type: str, value: float, source_data_id: Optional[int] = None) -> List[Alert]:
    rules = _get_rules(db, user_id, metric_type)
    created_alerts = []
    for rule in rules:
        if _match_condition(value, rule["condition"], rule["threshold_value"]):
            template_key = (rule["metric_type"], rule["condition"], rule["severity"])
            template = ALERT_TEMPLATES.get(template_key, {
                "type": f"{metric_type}_abnormal", "title": f"{metric_type}异常",
                "message": f"值{value}触发了{rule['condition']} {rule['threshold_value']}的规则",
            })
            alert = Alert(user_id=user_id, alert_type=template["type"], severity=rule["severity"],
                title=template["title"], message=template["message"].format(value=value, threshold=rule["threshold_value"]),
                trigger_value=str(value), threshold=f"{rule['condition']} {rule['threshold_value']}", source_data_id=source_data_id)
            db.add(alert)
            created_alerts.append(alert)
    if created_alerts:
        db.commit()
        # 通过事件总线发布预警创建事件（由 event_handlers 负责 WS 推送）
        for alert in created_alerts:
            event_bus.publish_nowait(EVENT_ALERT_CREATED, {
                "user_id": user_id,
                "alert_data": {
                    "id": alert.id,
                    "alert_type": alert.alert_type,
                    "severity": alert.severity,
                    "title": alert.title,
                    "message": alert.message,
                    "trigger_value": alert.trigger_value,
                    "created_at": alert.created_at.strftime("%Y-%m-%d %H:%M:%S") if alert.created_at else None,
                }
            })
    return created_alerts
