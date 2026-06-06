"""患者档案工具 - 建档、档案管理、并发症、设备管理"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta, date
from sqlalchemy import desc, and_
import json


def register(db, user_id):
    @tool
    def get_patient_profile(
        patient_name: Optional[str] = None,
        patient_id: Optional[int] = None,
        id_card_no: Optional[str] = None,
    ) -> str:
        """查询/查看患者的慢病档案信息。**当用户说"看XX的档案""查XX的档案""XX的档案信息"时，必须使用此工具。**
        查询后通常还需调用 navigate_to_page("patient_profile", patient_name="XX") 跳转到档案页面。

        参数:
        - patient_name: 患者姓名（模糊匹配，如"张三"）— **用户提到患者姓名时必须传入**
        - patient_id: 患者ID（精确匹配）
        - id_card_no: 身份证号（18位，精确匹配）

        返回: 患者档案详情（含patient_id，可用于后续导航）
        """
        try:
            from ...models import PatientProfile
            from ...models.user import User

            target_user_id = user_id

            # 按姓名查找患者
            if patient_name:
                patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
                if not patient:
                    return json.dumps({"message": f"未找到姓名包含「{patient_name}」的患者"}, ensure_ascii=False)
                target_user_id = patient.id
            elif patient_id:
                target_user_id = patient_id
            elif id_card_no:
                # 通过身份证号查找档案，再定位患者
                profile_by_id = db.query(PatientProfile).filter(
                    PatientProfile.id_card_no == id_card_no
                ).first()
                if profile_by_id:
                    target_user_id = profile_by_id.user_id
                else:
                    return json.dumps({"message": f"未找到身份证号 {id_card_no} 对应的患者档案"}, ensure_ascii=False)

            profile = db.query(PatientProfile).filter(
                PatientProfile.user_id == target_user_id
            ).first()

            if not profile:
                # 即使没有档案，也返回patient_id以便导航
                if patient_name:
                    return json.dumps({"message": f"患者「{patient_name}」(ID:{target_user_id})暂未建档", "patient_id": target_user_id}, ensure_ascii=False)
                return json.dumps({"message": "该患者暂未建档"}, ensure_ascii=False)

            return json.dumps({
                "patient_id": target_user_id,
                "diseases": profile.diseases,
                "family_history": profile.family_history,
                "risk_factors": profile.risk_factors,
                "allergy_history": profile.allergy_history,
                "medical_history": profile.medical_history,
                "diagnosis_date": str(profile.diagnosis_date) if profile.diagnosis_date else None,
                "risk_level": profile.risk_level,
                "managing_doctor": profile.managing_doctor,
                "baseline_data": profile.baseline_data,
                "created_at": profile.created_at.strftime("%Y-%m-%d %H:%M:%S") if profile.created_at else None,
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_patient_profile(
        action: str,
        diseases: Optional[str] = None,
        family_history: Optional[str] = None,
        risk_factors: Optional[str] = None,
        allergy_history: Optional[str] = None,
        medical_history: Optional[str] = None,
        diagnosis_date: Optional[str] = None,
        managing_doctor: Optional[str] = None,
        risk_level: Optional[str] = None,
    ) -> str:
        """
        管理患者慢病档案（创建/更新）

        参数:
        - action: 操作（create-创建建档, update-更新档案）
        - diseases: 疾病列表JSON，如'["hypertension","diabetes"]'
        - family_history: 家族史JSON，如'{"hypertension":true,"diabetes":false}'
        - risk_factors: 危险因素JSON，如'{"smoking":true,"drinking":false}'
        - allergy_history: 过敏史文本
        - medical_history: 病史文本
        - diagnosis_date: 诊断日期，格式YYYY-MM-DD
        - managing_doctor: 管理医生姓名
        - risk_level: 危险等级（low/medium/high/critical）

        返回: 操作结果
        """
        try:
            from ...models import PatientProfile

            if action == "create":
                existing = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
                if existing:
                    return json.dumps({"error": "该患者已有档案，请使用 update 操作"}, ensure_ascii=False)

                profile = PatientProfile(
                    user_id=user_id,
                    diseases=json.loads(diseases) if diseases else [],
                    family_history=json.loads(family_history) if family_history else {},
                    risk_factors=json.loads(risk_factors) if risk_factors else {},
                    allergy_history=allergy_history,
                    medical_history=medical_history,
                    diagnosis_date=datetime.strptime(diagnosis_date, "%Y-%m-%d").date() if diagnosis_date else None,
                    managing_doctor=managing_doctor,
                    risk_level=risk_level or "medium",
                )
                db.add(profile)
                db.commit()
                db.refresh(profile)

                return json.dumps({
                    "success": True,
                    "message": "已创建患者档案",
                    "profile_id": profile.id,
                }, ensure_ascii=False)

            elif action == "update":
                profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
                if not profile:
                    return json.dumps({"error": "该患者暂未建档，请先使用 create 操作"}, ensure_ascii=False)

                if diseases:
                    profile.diseases = json.loads(diseases)
                if family_history:
                    profile.family_history = json.loads(family_history)
                if risk_factors:
                    profile.risk_factors = json.loads(risk_factors)
                if allergy_history is not None:
                    profile.allergy_history = allergy_history
                if medical_history is not None:
                    profile.medical_history = medical_history
                if diagnosis_date:
                    profile.diagnosis_date = datetime.strptime(diagnosis_date, "%Y-%m-%d").date()
                if managing_doctor:
                    profile.managing_doctor = managing_doctor
                if risk_level:
                    profile.risk_level = risk_level

                db.commit()
                return json.dumps({"success": True, "message": "已更新患者档案"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def start_patient_enrollment(
        patient_name: Optional[str] = None,
        target_patient_id: Optional[int] = None,
        id_card_no: Optional[str] = None,
        diseases: Optional[str] = None,
        diabetes_type: Optional[str] = None,
        hypertension_grade: Optional[str] = None,
        diagnosis_date: Optional[str] = None,
        diagnosis_hospital: Optional[str] = None,
        ethnicity: Optional[str] = None,
        occupation: Optional[str] = None,
        allergy_history: Optional[str] = None,
    ) -> str:
        """跳转到慢病建档页面，用于**新建档案**或**继续完善未完成的档案**。
        **仅当用户明确说"建档""帮我建档""创建档案""新建档案"时使用此工具。**
        **禁止在用户说"看档案""查档案""查看档案信息"时使用此工具！查看档案请用 get_patient_profile + navigate_to_page。**

        流程:
        1. 如果指定了患者姓名/ID，先查找该患者
        2. 检查目标患者是否已有档案
        3. 将已收集的信息作为 params 传给建档页面进行预填

        参数:
        - patient_name: 目标患者姓名（如"张三"，用于查找患者ID）
        - target_patient_id: 目标患者ID（如果已知）
        - id_card_no: 身份证号（18位），如果用户在对话中提供了
        - diseases: 病种JSON，如 '["hypertension","diabetes"]'
        - diabetes_type: 糖尿病分型 (type1/type2/gestational/other)
        - hypertension_grade: 高血压分级 (1/2/3)
        - diagnosis_date: 确诊日期 YYYY-MM-DD
        - diagnosis_hospital: 确诊医院
        - ethnicity: 民族
        - occupation: 职业
        - allergy_history: 过敏史

        返回: 导航指令（携带预填参数）或已有档案信息
        """
        try:
            from ...models import PatientProfile
            from ...models.user import User

            # 0. 确定目标患者ID
            target_id = user_id
            if patient_name:
                patient = db.query(User).filter(User.name.ilike(f"%{patient_name}%")).first()
                if patient:
                    target_id = patient.id
            elif target_patient_id:
                target_id = target_patient_id

            # 1. 检查当前用户是否已有档案
            existing = db.query(PatientProfile).filter(PatientProfile.user_id == target_id).first()

            # 2. 如果提供了身份证号，查找对应档案
            found_by_id = None
            if id_card_no and len(id_card_no) == 18:
                found_by_id = db.query(PatientProfile).filter(
                    PatientProfile.id_card_no == id_card_no
                ).first()
                if found_by_id:
                    target_id = found_by_id.user_id

            # 3. 构建预填参数
            prefill = {}
            # 始终携带目标患者ID，确保页面加载正确患者
            prefill["patient_id"] = target_id
            if id_card_no:
                prefill["id_card_no"] = id_card_no
            if diseases:
                prefill["diseases"] = diseases  # JSON string, frontend will parse
            if diabetes_type:
                prefill["diabetes_type"] = diabetes_type
            if hypertension_grade:
                prefill["hypertension_grade"] = hypertension_grade
            if diagnosis_date:
                prefill["diagnosis_date"] = diagnosis_date
            if diagnosis_hospital:
                prefill["diagnosis_hospital"] = diagnosis_hospital
            if ethnicity:
                prefill["ethnicity"] = ethnicity
            if occupation:
                prefill["occupation"] = occupation
            if allergy_history:
                prefill["allergy_history"] = allergy_history

            # 4. 构建状态信息
            status_msg = ""
            if found_by_id:
                status_msg = f"已找到身份证号 {id_card_no} 对应的档案（档案编号: {found_by_id.profile_no or '待生成'}），跳转后将自动加载已有数据。"
                prefill["lookup_id_card"] = id_card_no
            elif existing:
                completed = existing.completed_steps or []
                status_msg = f"当前患者已有档案（已完成 {len(completed)}/8 步），跳转后将继续完善。"
            else:
                status_msg = "当前患者暂无档案，跳转后可开始新建。"

            # 5. 返回导航指令
            return json.dumps({
                "__navigation__": True,
                "auto_navigate": True,
                "path": "/patient-profile",
                "title": "慢病建档",
                "reason": status_msg,
                "params": prefill,
            }, ensure_ascii=False)

        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_complication(
        action: str,
        complication_type: Optional[str] = None,
        name: Optional[str] = None,
        diagnosed_date: Optional[str] = None,
        severity: Optional[str] = None,
        notes: Optional[str] = None,
        complication_id: Optional[int] = None,
    ) -> str:
        """
        管理并发症记录（添加/查询/更新状态）

        参数:
        - action: 操作（add-添加并发症, list-查询并发症, update-更新状态）
        - complication_type: 并发症类型（retinopathy-视网膜病变, nephropathy-肾病, neuropathy-神经病变, cardiovascular-心血管, foot_disease-足部病变, other-其他）
        - name: 并发症名称
        - diagnosed_date: 诊断日期 YYYY-MM-DD
        - severity: 严重程度（mild-轻度, moderate-中度, severe-重度）
        - notes: 备注
        - complication_id: 并发症ID（更新时必填）

        返回: 操作结果
        """
        try:
            from ...models import Complication

            if action == "add":
                if not complication_type or not name:
                    return json.dumps({"error": "添加并发症需要 complication_type 和 name"}, ensure_ascii=False)

                comp = Complication(
                    user_id=user_id,
                    complication_type=complication_type,
                    name=name,
                    diagnosed_date=datetime.strptime(diagnosed_date, "%Y-%m-%d").date() if diagnosed_date else None,
                    severity=severity or "mild",
                    notes=notes,
                    status="active",
                )
                db.add(comp)
                db.commit()
                db.refresh(comp)

                return json.dumps({
                    "success": True,
                    "message": f"已记录并发症：{name}",
                    "complication_id": comp.id,
                }, ensure_ascii=False)

            elif action == "list":
                comps = db.query(Complication).filter(
                    and_(Complication.user_id == user_id, Complication.status == "active")
                ).all()

                if not comps:
                    return json.dumps({"message": "暂无并发症记录", "data": []}, ensure_ascii=False)

                result = []
                for c in comps:
                    result.append({
                        "id": c.id,
                        "complication_type": c.complication_type,
                        "name": c.name,
                        "diagnosed_date": str(c.diagnosed_date) if c.diagnosed_date else None,
                        "severity": c.severity,
                        "notes": c.notes,
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "update":
                if not complication_id:
                    return json.dumps({"error": "更新需要 complication_id"}, ensure_ascii=False)
                comp = db.query(Complication).filter(Complication.id == complication_id).first()
                if not comp:
                    return json.dumps({"error": "并发症记录不存在"}, ensure_ascii=False)
                if severity:
                    comp.severity = severity
                if notes:
                    comp.notes = notes
                db.commit()
                return json.dumps({"success": True, "message": f"已更新并发症：{comp.name}"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_device(
        action: str,
        device_type: Optional[str] = None,
        device_name: Optional[str] = None,
        device_sn: Optional[str] = None,
        brand: Optional[str] = None,
        device_id: Optional[int] = None,
    ) -> str:
        """
        管理健康监测设备（绑定/查询/解绑）

        参数:
        - action: 操作类型（bind-绑定设备, list-查询设备, unbind-解绑设备）
        - device_type: 设备类型（blood_glucose_meter-血糖仪, blood_pressure_monitor-血压计, weight_scale-体重秤, smartwatch-智能手表, other-其他）
        - device_name: 设备名称（绑定时必填）
        - device_sn: 设备序列号（绑定时必填）
        - brand: 品牌（可选）
        - device_id: 设备ID（解绑时必填）

        返回: 操作结果
        """
        try:
            from ...models import Device

            if action == "bind":
                if not device_name or not device_sn or not device_type:
                    return json.dumps({"error": "绑定设备需要 device_type、device_name、device_sn"}, ensure_ascii=False)

                existing = db.query(Device).filter(Device.device_sn == device_sn).first()
                if existing:
                    return json.dumps({"error": f"设备序列号 {device_sn} 已被绑定"}, ensure_ascii=False)

                device = Device(
                    user_id=user_id,
                    device_type=device_type,
                    device_name=device_name,
                    device_sn=device_sn,
                    brand=brand,
                    status="bound",
                )
                db.add(device)
                db.commit()
                db.refresh(device)

                type_names = {
                    "blood_glucose_meter": "血糖仪",
                    "blood_pressure_monitor": "血压计",
                    "weight_scale": "体重秤",
                    "smartwatch": "智能手表",
                }
                return json.dumps({
                    "success": True,
                    "message": f"已绑定{type_names.get(device_type, device_type)}：{device_name}",
                    "device_id": device.id,
                }, ensure_ascii=False)

            elif action == "list":
                devices = db.query(Device).filter(
                    and_(Device.user_id == user_id, Device.status == "bound")
                ).all()

                if not devices:
                    return json.dumps({"message": "当前没有绑定的设备", "data": []}, ensure_ascii=False)

                result = []
                for d in devices:
                    result.append({
                        "id": d.id,
                        "device_type": d.device_type,
                        "device_name": d.device_name,
                        "device_sn": d.device_sn,
                        "brand": d.brand,
                        "last_sync_at": d.last_sync_at.strftime("%Y-%m-%d %H:%M") if d.last_sync_at else None,
                        "bind_at": d.bind_at.strftime("%Y-%m-%d %H:%M") if d.bind_at else None,
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "unbind":
                if not device_id:
                    return json.dumps({"error": "解绑设备需要 device_id"}, ensure_ascii=False)
                device = db.query(Device).filter(
                    and_(Device.id == device_id, Device.user_id == user_id)
                ).first()
                if not device:
                    return json.dumps({"error": "设备不存在"}, ensure_ascii=False)
                device.status = "unbound"
                db.commit()
                return json.dumps({"success": True, "message": f"已解绑设备：{device.device_name}"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [get_patient_profile, manage_patient_profile, start_patient_enrollment, manage_complication, manage_device]
