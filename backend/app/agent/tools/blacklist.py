"""黑名单工具 - 黑名单检查、添加与移除"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def check_blacklist(patient_id: int) -> str:
        """检查患者是否在黑名单中。"""
        try:
            from ...models.blacklist import Blacklist
            entries = db.query(Blacklist).filter(Blacklist.patient_id == patient_id, Blacklist.is_active == True).all()
            if entries:
                types = [e.type for e in entries]
                return json.dumps({"is_blacklisted": True, "types": types, "message": f"患者在黑名单中，类型: {', '.join(types)}"}, ensure_ascii=False)
            return json.dumps({"is_blacklisted": False, "message": "患者不在黑名单中"}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def add_to_blacklist(
        patient_id: int,
        type: str,
        reason: str = None,
    ) -> str:
        """将患者加入黑名单。type可选: death(死亡)/no_contact(失联)/refusal(拒访)/ai_detected(AI检测)/other。"""
        try:
            from ...models.blacklist import Blacklist
            existing = db.query(Blacklist).filter(
                Blacklist.patient_id == patient_id, Blacklist.type == type, Blacklist.is_active == True
            ).first()
            if existing:
                return json.dumps({"message": f"患者已在黑名单中(类型: {type})"}, ensure_ascii=False)
            entry = Blacklist(patient_id=patient_id, type=type, reason=reason, source="ai")
            db.add(entry)
            db.commit()
            return json.dumps({"success": True, "message": f"已将患者加入黑名单(类型: {type})"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def remove_from_blacklist(patient_id: int, type: str = None) -> str:
        """将患者从黑名单移除。不指定type则移除所有类型。"""
        try:
            from ...models.blacklist import Blacklist
            query = db.query(Blacklist).filter(Blacklist.patient_id == patient_id, Blacklist.is_active == True)
            if type:
                query = query.filter(Blacklist.type == type)
            entries = query.all()
            for e in entries:
                e.is_active = False
            db.commit()
            return json.dumps({"success": True, "removed": len(entries), "message": f"已移除{len(entries)}条黑名单记录"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [check_blacklist, add_to_blacklist, remove_from_blacklist]
