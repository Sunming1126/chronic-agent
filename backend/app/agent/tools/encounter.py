"""就诊记录工具 - 创建就诊记录、自动建档、手机/身份证去重"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta
import json


def register(db, user_id):
    @tool
    def manage_encounter(
        action: str,
        patient_name: Optional[str] = None,
        phone: Optional[str] = None,
        id_card_no: Optional[str] = None,
        gender: Optional[str] = None,
        age: Optional[int] = None,
        encounter_type: Optional[str] = None,
        encounter_date: Optional[str] = None,
        department: Optional[str] = None,
        doctor_name: Optional[str] = None,
        diagnosis: Optional[str] = None,
        summary: Optional[str] = None,
        detail: Optional[str] = None,
        status: Optional[str] = None,
        encounter_id: Optional[int] = None,
        patient_id: Optional[int] = None,
    ) -> str:
        """
        管理就诊记录（创建/查询/更新）。创建时自动按手机号或身份证号去重患者，并自动建档。

        **当用户提到"门诊""住院""体检""就诊""接诊""入院""出院"等需求时使用此工具。**

        参数:
        - action: 操作类型（create-新建就诊, list-查询就诊记录, update-更新, detail-查看详情）
        - patient_name: 患者姓名（创建时必填）
        - phone: 手机号（创建时必填，用于去重）
        - id_card_no: 身份证号（18位，可选，用于去重）
        - gender: 性别（male-男/female-女）
        - age: 年龄
        - encounter_type: 就诊类型（outpatient-门诊/inpatient-住院/exam-体检）（创建时必填）
        - encounter_date: 就诊日期 YYYY-MM-DD（创建时必填）
        - department: 科室
        - doctor_name: 接诊医生
        - diagnosis: 诊断
        - summary: 就诊摘要
        - detail: 类型特有字段JSON（住院:{"admit_date","discharge_date","bed_no"}, 门诊:{"chief_complaint","prescription"}, 体检:{"package_name"}）
        - status: 就诊状态（scheduled-已预约/in_progress-进行中/completed-已完成/cancelled-已取消）
        - encounter_id: 就诊记录ID（更新/详情时使用）
        - patient_id: 患者ID（查询时可直接指定）

        返回: 操作结果或表单提示
        """
        try:
            from ...models.encounter import Encounter
            from ...models.user import User
            from ...models.patient_profile import PatientProfile

            if action == "create":
                # ── 日期智能解析：支持"今天""昨天"等自然语言 ──
                if encounter_date:
                    date_aliases = {
                        "今天": datetime.now().strftime("%Y-%m-%d"),
                        "昨天": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                        "前天": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
                    }
                    encounter_date = date_aliases.get(encounter_date.strip(), encounter_date)

                # ── 必填字段校验，缺少时返回表单提示 ──
                missing = []
                if not patient_name or patient_name.strip() in ("患者", "未知", "无", ""):
                    missing.append({
                        "field": "patient_name", "label": "患者姓名",
                        "type": "text", "required": True,
                    })
                if not phone:
                    missing.append({
                        "field": "phone", "label": "手机号",
                        "type": "text", "required": True,
                        "placeholder": "11位手机号",
                    })
                if not encounter_type:
                    missing.append({
                        "field": "encounter_type", "label": "就诊类型",
                        "type": "select", "required": True,
                        "options": [
                            {"value": "outpatient", "label": "门诊"},
                            {"value": "inpatient", "label": "住院"},
                            {"value": "exam", "label": "体检"},
                        ],
                    })
                if not encounter_date:
                    missing.append({
                        "field": "encounter_date", "label": "就诊日期",
                        "type": "date", "required": True,
                        "placeholder": "YYYY-MM-DD",
                    })

                if missing:
                    # 返回表单 + 已收集的值
                    collected = {}
                    if patient_name:
                        collected["patient_name"] = patient_name
                    if phone:
                        collected["phone"] = phone
                    if id_card_no:
                        collected["id_card_no"] = id_card_no
                    if gender:
                        collected["gender"] = gender
                    if age is not None:
                        collected["age"] = age
                    if encounter_type:
                        collected["encounter_type"] = encounter_type
                    if encounter_date:
                        collected["encounter_date"] = encounter_date
                    if department:
                        collected["department"] = department
                    if doctor_name:
                        collected["doctor_name"] = doctor_name
                    if diagnosis:
                        collected["diagnosis"] = diagnosis

                    return json.dumps({
                        "__form__": True,
                        "title": "新建就诊记录",
                        "message": "请补充以下必填信息后确认保存：",
                        "fields": missing + [
                            {"field": "gender", "label": "性别", "type": "select", "required": False,
                             "options": [{"value": "male", "label": "男"}, {"value": "female", "label": "女"}]},
                            {"field": "age", "label": "年龄", "type": "number", "required": False},
                            {"field": "id_card_no", "label": "身份证号", "type": "text", "required": False,
                             "placeholder": "18位身份证号"},
                            {"field": "department", "label": "科室", "type": "text", "required": False},
                            {"field": "doctor_name", "label": "接诊医生", "type": "text", "required": False},
                            {"field": "diagnosis", "label": "诊断", "type": "text", "required": False},
                        ],
                        "collected": collected,
                        "confirm_action": "manage_encounter",
                        "confirm_label": "确认保存",
                    }, ensure_ascii=False)

                # ── 患者去重：先按手机号查，再按身份证号查 ──
                existing_user = None
                if phone:
                    existing_user = db.query(User).filter(User.phone == phone).first()
                if not existing_user and id_card_no and len(id_card_no) == 18:
                    profile = db.query(PatientProfile).filter(
                        PatientProfile.id_card_no == id_card_no
                    ).first()
                    if profile:
                        existing_user = db.query(User).filter(User.id == profile.user_id).first()

                is_new_patient = False
                if existing_user:
                    target_user = existing_user
                    # 更新可能缺失的基本信息
                    if patient_name and (not target_user.name or target_user.name in ("未知患者", "")):
                        target_user.name = patient_name
                    if gender and not target_user.gender:
                        target_user.gender = gender
                    if age and not target_user.age:
                        target_user.age = age
                else:
                    # 创建新患者（username 用手机号，disease_type 默认 diabetes）
                    from ...models.user import DiseaseType
                    target_user = User(
                        username=phone or f"p_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        name=patient_name,
                        phone=phone,
                        gender=gender,
                        age=age,
                        disease_type=DiseaseType.DIABETES,
                        patient_source=encounter_type,
                        created_at=datetime.now(),
                    )
                    db.add(target_user)
                    db.flush()
                    is_new_patient = True

                # ── 创建就诊记录 ──
                enc = Encounter(
                    user_id=target_user.id,
                    encounter_type=encounter_type,
                    encounter_date=datetime.strptime(encounter_date, "%Y-%m-%d"),
                    department=department,
                    doctor_name=doctor_name,
                    diagnosis=diagnosis,
                    summary=summary,
                    detail=json.loads(detail) if detail else None,
                    status=status or "completed",
                )
                db.add(enc)
                db.flush()

                # ── 自动建档 ──
                auto_enrolled = False
                existing_profile = db.query(PatientProfile).filter(
                    PatientProfile.user_id == target_user.id
                ).first()
                if not existing_profile:
                    new_profile = PatientProfile(
                        user_id=target_user.id,
                        id_card_no=id_card_no,
                        source_encounter_id=enc.id,
                        enrollment_date=datetime.now(),
                    )
                    db.add(new_profile)
                    auto_enrolled = True
                else:
                    # 已有档案，回填身份证号（如果之前没有）
                    if id_card_no and not existing_profile.id_card_no:
                        existing_profile.id_card_no = id_card_no
                    if not existing_profile.source_encounter_id:
                        existing_profile.source_encounter_id = enc.id

                db.commit()

                # 构建结果消息
                type_labels = {"outpatient": "门诊", "inpatient": "住院", "exam": "体检"}
                msg_parts = [
                    f"已创建{type_labels.get(encounter_type, encounter_type)}就诊记录",
                ]
                if is_new_patient:
                    msg_parts.append(f"新建患者「{patient_name}」(ID:{target_user.id})")
                else:
                    msg_parts.append(f"匹配到已有患者「{target_user.name}」(ID:{target_user.id})")
                if auto_enrolled:
                    msg_parts.append("已自动建档")

                return json.dumps({
                    "success": True,
                    "message": "，".join(msg_parts),
                    "encounter_id": enc.id,
                    "patient_id": target_user.id,
                    "is_new_patient": is_new_patient,
                    "auto_enrolled": auto_enrolled,
                    "__buttons__": [
                        {"label": "查看患者档案", "action": "navigate", "path": "/patient-profile",
                         "params": {"patient_id": target_user.id}},
                        {"label": "录入健康数据", "action": "navigate", "path": "/health-data",
                         "params": {"patient_id": target_user.id}},
                        {"label": "创建随访计划", "action": "tool_call", "tool": "manage_follow_up",
                         "params": {"action": "create", "patient_id": target_user.id}},
                    ],
                }, ensure_ascii=False)

            elif action == "list":
                # 查询就诊记录 — 支持按 patient_id / patient_name / phone 查找
                target_id = patient_id
                if not target_id and (patient_name or phone):
                    # 按姓名或手机号查找患者
                    user_q = db.query(User)
                    if phone:
                        user_q = user_q.filter(User.phone == phone)
                    elif patient_name:
                        user_q = user_q.filter(User.name == patient_name)
                    found_user = user_q.first()
                    if found_user:
                        target_id = found_user.id
                    else:
                        return json.dumps({"message": f"未找到患者「{patient_name or phone}」", "data": []}, ensure_ascii=False)
                if not target_id:
                    target_id = user_id
                q = db.query(Encounter).filter(Encounter.user_id == target_id)
                if encounter_type:
                    q = q.filter(Encounter.encounter_type == encounter_type)
                records = q.order_by(Encounter.encounter_date.desc()).limit(20).all()

                if not records:
                    return json.dumps({"message": "暂无就诊记录", "data": []}, ensure_ascii=False)

                type_labels = {"outpatient": "门诊", "inpatient": "住院", "exam": "体检"}
                result = []
                for r in records:
                    result.append({
                        "id": r.id,
                        "encounter_type": r.encounter_type,
                        "type_label": type_labels.get(r.encounter_type, r.encounter_type),
                        "encounter_date": r.encounter_date.strftime("%Y-%m-%d") if r.encounter_date else None,
                        "department": r.department,
                        "doctor_name": r.doctor_name,
                        "diagnosis": r.diagnosis,
                        "status": r.status,
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "detail":
                if not encounter_id:
                    return json.dumps({"error": "查看详情需要 encounter_id"}, ensure_ascii=False)
                enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
                if not enc:
                    return json.dumps({"error": "就诊记录不存在"}, ensure_ascii=False)

                return json.dumps({
                    "id": enc.id,
                    "user_id": enc.user_id,
                    "encounter_type": enc.encounter_type,
                    "encounter_date": enc.encounter_date.strftime("%Y-%m-%d") if enc.encounter_date else None,
                    "department": enc.department,
                    "doctor_name": enc.doctor_name,
                    "diagnosis": enc.diagnosis,
                    "summary": enc.summary,
                    "detail": enc.detail,
                    "status": enc.status,
                    "created_at": enc.created_at.strftime("%Y-%m-%d %H:%M:%S") if enc.created_at else None,
                }, ensure_ascii=False)

            elif action == "update":
                if not encounter_id:
                    return json.dumps({"error": "更新需要 encounter_id"}, ensure_ascii=False)
                enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
                if not enc:
                    return json.dumps({"error": "就诊记录不存在"}, ensure_ascii=False)

                if department:
                    enc.department = department
                if doctor_name:
                    enc.doctor_name = doctor_name
                if diagnosis:
                    enc.diagnosis = diagnosis
                if summary:
                    enc.summary = summary
                if detail:
                    enc.detail = json.loads(detail)
                if status:
                    enc.status = status
                if encounter_date:
                    enc.encounter_date = datetime.strptime(encounter_date, "%Y-%m-%d")

                db.commit()
                return json.dumps({"success": True, "message": "已更新就诊记录"}, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [manage_encounter]
