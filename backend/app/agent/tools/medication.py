"""用药管理工具 - 药物管理、服药打卡、依从性分析"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def manage_medication(
        action: str,
        name: Optional[str] = None,
        dosage: Optional[str] = None,
        frequency: Optional[str] = None,
        time_slots: Optional[str] = None,
        purpose: Optional[str] = None,
        medication_id: Optional[int] = None,
    ) -> str:
        """
        管理用药信息

        参数:
        - action: 操作类型（add-添加, list-查询, stop-停用）
        - name: 药品名称（添加时必填）
        - dosage: 剂量（如"500mg"）
        - frequency: 频次（如"每日两次"）
        - time_slots: 服药时间点（JSON字符串，如'["08:00","20:00"]'）
        - purpose: 用途（如"降血糖"）
        - medication_id: 药物ID（停用时必填）

        返回: 操作结果
        """
        try:
            from ...models import Medication

            if action == "add":
                if not name:
                    return json.dumps({"error": "添加药物需要药品名称"}, ensure_ascii=False)

                slots = None
                if time_slots:
                    try:
                        slots = json.loads(time_slots)
                    except:
                        slots = [time_slots]

                med = Medication(
                    user_id=user_id,
                    name=name,
                    dosage=dosage,
                    frequency=frequency,
                    time_slots=slots,
                    purpose=purpose,
                    start_date=date.today(),
                )
                db.add(med)
                db.commit()
                db.refresh(med)

                return json.dumps({
                    "success": True,
                    "message": f"已添加药物：{name}",
                    "medication_id": med.id,
                    "details": {
                        "name": name,
                        "dosage": dosage,
                        "frequency": frequency,
                        "time_slots": slots,
                        "purpose": purpose,
                    }
                }, ensure_ascii=False)

            elif action == "list":
                meds = db.query(Medication).filter(
                    and_(Medication.user_id == user_id, Medication.is_active == True)
                ).all()

                if not meds:
                    return json.dumps({"message": "当前没有在用药物", "data": []}, ensure_ascii=False)

                result = []
                for m in meds:
                    result.append({
                        "id": m.id,
                        "name": m.name,
                        "dosage": m.dosage,
                        "frequency": m.frequency,
                        "time_slots": m.time_slots,
                        "purpose": m.purpose,
                        "start_date": str(m.start_date) if m.start_date else None,
                    })

                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "stop":
                if not medication_id and not name:
                    return json.dumps({"error": "停用药物需要medication_id或药品名称"}, ensure_ascii=False)

                if medication_id:
                    med = db.query(Medication).filter(Medication.id == medication_id).first()
                else:
                    med = db.query(Medication).filter(
                        and_(Medication.user_id == user_id, Medication.name == name, Medication.is_active == True)
                    ).first()

                if not med:
                    return json.dumps({"error": "未找到该药物"}, ensure_ascii=False)

                med.is_active = False
                db.commit()
                return json.dumps({"success": True, "message": f"已停用药物：{med.name}"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def log_medication(medication_name: str, status: str = "taken") -> str:
        """
        服药打卡

        参数:
        - medication_name: 药品名称
        - status: 状态（taken-已服, missed-漏服, skipped-跳过）

        返回: 打卡结果
        """
        try:
            from ...models import Medication, MedicationLog

            med = db.query(Medication).filter(
                and_(Medication.user_id == user_id, Medication.name.contains(medication_name), Medication.is_active == True)
            ).first()

            if not med:
                return json.dumps({"error": f"未找到在用药物：{medication_name}"}, ensure_ascii=False)

            log = MedicationLog(
                user_id=user_id,
                medication_id=med.id,
                scheduled_time=datetime.now(),
                taken_time=datetime.now() if status == "taken" else None,
                status=status,
            )
            db.add(log)
            db.commit()

            return json.dumps({
                "success": True,
                "message": f"已记录{med.name}服药状态：{status}",
                "medication": med.name,
                "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def check_medication_adherence(days: int = 7) -> str:
        """
        查询用药依从性

        参数:
        - days: 统计最近多少天，默认7天

        返回: 依从性统计结果
        """
        try:
            from ...models import MedicationLog

            start_date = datetime.now() - timedelta(days=days)
            logs = db.query(MedicationLog).filter(
                and_(MedicationLog.user_id == user_id, MedicationLog.created_at >= start_date)
            ).all()

            if not logs:
                return json.dumps({"message": f"最近{days}天没有服药记录"}, ensure_ascii=False)

            total = len(logs)
            taken = sum(1 for l in logs if l.status == "taken")
            missed = sum(1 for l in logs if l.status == "missed")
            skipped = sum(1 for l in logs if l.status == "skipped")
            rate = round(taken / total * 100, 1)

            return json.dumps({
                "period_days": days,
                "total": total,
                "taken": taken,
                "missed": missed,
                "skipped": skipped,
                "adherence_rate": rate,
                "analysis": f"最近{days}天用药依从性{rate}%，共{total}次记录，按时服药{taken}次，漏服{missed}次。"
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [manage_medication, log_medication, check_medication_adherence]
