"""患者标签工具 - 标签管理、标签筛选、患者画像"""

from langchain.tools import tool
from typing import Optional
from sqlalchemy import desc
import json


def register(db, user_id):
    @tool
    def manage_patient_tags(
        action: str,
        patient_id: int = None,
        tag_name: str = None,
        tag_ids: str = None,
    ) -> str:
        """管理患者标签。action: list(列出标签)/add(添加标签)/remove(移除标签)。tag_ids为逗号分隔的标签ID。"""
        try:
            from ...models.patient_tag import PatientTag, PatientTagMap
            if action == "list":
                if patient_id:
                    maps = db.query(PatientTagMap).filter(PatientTagMap.patient_id == patient_id).all()
                    tag_ids_list = [m.tag_id for m in maps]
                    tags = db.query(PatientTag).filter(PatientTag.id.in_(tag_ids_list)).all() if tag_ids_list else []
                    result = [{"id": t.id, "name": t.name, "color": t.color} for t in tags]
                    return json.dumps({"tags": result}, ensure_ascii=False)
                else:
                    tags = db.query(PatientTag).all()
                    result = [{"id": t.id, "name": t.name, "color": t.color, "patient_count": t.patient_count} for t in tags]
                    return json.dumps({"tags": result}, ensure_ascii=False)
            elif action == "add" and patient_id and tag_ids:
                ids = [int(x.strip()) for x in tag_ids.split(",")]
                added = 0
                for tid in ids:
                    existing = db.query(PatientTagMap).filter(PatientTagMap.patient_id == patient_id, PatientTagMap.tag_id == tid).first()
                    if not existing:
                        db.add(PatientTagMap(patient_id=patient_id, tag_id=tid))
                        added += 1
                db.commit()
                return json.dumps({"success": True, "added": added}, ensure_ascii=False)
            elif action == "remove" and patient_id and tag_ids:
                ids = [int(x.strip()) for x in tag_ids.split(",")]
                removed = db.query(PatientTagMap).filter(PatientTagMap.patient_id == patient_id, PatientTagMap.tag_id.in_(ids)).delete(synchronize_session=False)
                db.commit()
                return json.dumps({"success": True, "removed": removed}, ensure_ascii=False)
            return json.dumps({"error": "无效的操作参数"}, ensure_ascii=False)
        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def filter_patients_by_tag(tag_ids: str, page: int = 1) -> str:
        """按标签筛选患者。tag_ids为逗号分隔的标签ID，多个标签为AND关系。"""
        try:
            from sqlalchemy import func as sa_func
            from ...models import User
            from ...models.patient_tag import PatientTagMap
            ids = [int(x.strip()) for x in tag_ids.split(",") if x.strip()]
            subq = db.query(PatientTagMap.patient_id).filter(
                PatientTagMap.tag_id.in_(ids)
            ).group_by(PatientTagMap.patient_id).having(
                sa_func.count(sa_func.distinct(PatientTagMap.tag_id)) == len(ids)
            ).subquery()
            patients = db.query(User).filter(User.id.in_(db.query(subq.c.patient_id))).offset((page - 1) * 20).limit(20).all()
            result = [{"id": p.id, "name": p.name or p.username, "disease_type": str(p.disease_type.value) if p.disease_type else None} for p in patients]
            return json.dumps({"patients": result, "count": len(result)}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def get_patient_portrait(patient_id: int) -> str:
        """获取患者画像：基本信息+标签+最近健康数据+预警+用药。"""
        try:
            from ...models import User, BloodGlucose, Alert, Medication
            from ...models.patient_tag import PatientTag, PatientTagMap
            user = db.query(User).filter(User.id == patient_id).first()
            if not user:
                return json.dumps({"error": "患者不存在"}, ensure_ascii=False)
            # 标签
            tag_maps = db.query(PatientTagMap).filter(PatientTagMap.patient_id == patient_id).all()
            tags = db.query(PatientTag).filter(PatientTag.id.in_([m.tag_id for m in tag_maps])).all() if tag_maps else []
            # 最近血糖
            recent_bg = db.query(BloodGlucose).filter(BloodGlucose.user_id == patient_id).order_by(desc(BloodGlucose.measured_at)).limit(3).all()
            # 未处理预警
            alerts = db.query(Alert).filter(Alert.user_id == patient_id, Alert.is_handled == False).count()
            # 当前用药
            meds = db.query(Medication).filter(Medication.user_id == patient_id, Medication.is_active == True).all()
            portrait = {
                "name": user.name or user.username,
                "age": user.age,
                "disease_type": str(user.disease_type.value) if user.disease_type else None,
                "tags": [{"name": t.name, "color": t.color} for t in tags],
                "recent_blood_glucose": [{"value": g.value, "date": g.measured_at.strftime("%m-%d")} for g in recent_bg],
                "unhandled_alerts": alerts,
                "medications": [{"name": m.name, "dosage": m.dosage} for m in meds],
            }
            return json.dumps(portrait, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [manage_patient_tags, filter_patients_by_tag, get_patient_portrait]
