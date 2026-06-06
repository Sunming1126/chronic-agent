"""体检报告工具 - 创建体检就诊记录 + 引导上传报告解读"""

from langchain.tools import tool
from typing import Optional
from datetime import datetime, timedelta
import json


def register(db, user_id):
    @tool
    def upload_exam_report(
        patient_name: Optional[str] = None,
        phone: Optional[str] = None,
        id_card_no: Optional[str] = None,
        patient_id: Optional[int] = None,
        exam_date: Optional[str] = None,
        exam_type: Optional[str] = None,
        department: Optional[str] = None,
        package_name: Optional[str] = None,
    ) -> str:
        """
        创建体检就诊记录并引导用户上传体检报告进行AI解读。
        自动按手机号/身份证号去重患者，自动建档，创建体检类型的Encounter，然后跳转到报告上传解读页面。

        **当用户提到"体检报告""上传报告""报告解读""体检解读""导入体检"等需求时使用此工具。**

        参数:
        - patient_name: 患者姓名（必填）
        - phone: 手机号（必填，用于去重）
        - id_card_no: 身份证号（可选，18位，用于去重）
        - patient_id: 患者ID（如已知可直接指定，跳过去重）
        - exam_date: 体检日期 YYYY-MM-DD（必填）
        - exam_type: 体检类型（如：年度体检、入职体检、专项体检）
        - department: 体检机构/科室
        - package_name: 体检套餐名称

        返回: 就诊记录创建结果 + 上传引导
        """
        try:
            from ...models.encounter import Encounter
            from ...models.user import User
            from ...models.patient_profile import PatientProfile
            from ...models.exam import ExamReport

            # ── 日期智能解析 ──
            if exam_date:
                date_aliases = {
                    "今天": datetime.now().strftime("%Y-%m-%d"),
                    "昨天": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
                    "前天": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
                }
                exam_date = date_aliases.get(exam_date.strip(), exam_date)

            # ── 必填字段校验 ──
            missing = []
            if not patient_name and not patient_id:
                missing.append({
                    "field": "patient_name", "label": "患者姓名",
                    "type": "text", "required": True,
                })
            if not phone and not patient_id:
                missing.append({
                    "field": "phone", "label": "手机号",
                    "type": "text", "required": True,
                    "placeholder": "11位手机号",
                })
            if not exam_date:
                missing.append({
                    "field": "exam_date", "label": "体检日期",
                    "type": "date", "required": True,
                    "placeholder": "YYYY-MM-DD",
                })

            if missing:
                collected = {}
                if patient_name:
                    collected["patient_name"] = patient_name
                if phone:
                    collected["phone"] = phone
                if id_card_no:
                    collected["id_card_no"] = id_card_no
                if patient_id:
                    collected["patient_id"] = patient_id
                if exam_date:
                    collected["exam_date"] = exam_date
                if exam_type:
                    collected["exam_type"] = exam_type
                if department:
                    collected["department"] = department
                if package_name:
                    collected["package_name"] = package_name

                return json.dumps({
                    "__form__": True,
                    "title": "上传体检报告",
                    "message": "请补充以下必填信息后确认：",
                    "fields": missing + [
                        {"field": "id_card_no", "label": "身份证号", "type": "text", "required": False,
                         "placeholder": "18位身份证号"},
                        {"field": "exam_type", "label": "体检类型", "type": "select", "required": False,
                         "options": [
                             {"value": "年度体检", "label": "年度体检"},
                             {"value": "入职体检", "label": "入职体检"},
                             {"value": "专项体检", "label": "专项体检"},
                             {"value": "慢病复查", "label": "慢病复查"},
                         ]},
                        {"field": "department", "label": "体检机构", "type": "text", "required": False},
                        {"field": "package_name", "label": "套餐名称", "type": "text", "required": False},
                    ],
                    "collected": collected,
                    "confirm_action": "upload_exam_report",
                    "confirm_label": "确认并上传报告",
                }, ensure_ascii=False)

            # ── 确定患者 ──
            target_user = None
            is_new_patient = False

            if patient_id:
                target_user = db.query(User).filter(User.id == patient_id).first()
            else:
                # 手机号去重
                if phone:
                    target_user = db.query(User).filter(User.phone == phone).first()
                # 身份证号去重
                if not target_user and id_card_no and len(id_card_no) == 18:
                    profile = db.query(PatientProfile).filter(
                        PatientProfile.id_card_no == id_card_no
                    ).first()
                    if profile:
                        target_user = db.query(User).filter(User.id == profile.user_id).first()

            if not target_user:
                from ...models.user import DiseaseType
                target_user = User(
                    username=phone or f"p_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    name=patient_name,
                    phone=phone,
                    disease_type=DiseaseType.DIABETES,
                    patient_source="exam",
                    created_at=datetime.now(),
                )
                db.add(target_user)
                db.flush()
                is_new_patient = True

            # ── 创建体检 Encounter ──
            enc = Encounter(
                user_id=target_user.id,
                encounter_type="exam",
                encounter_date=datetime.strptime(exam_date, "%Y-%m-%d"),
                department=department,
                summary=f"体检{'(' + exam_type + ')' if exam_type else ''}",
                detail={"package_name": package_name} if package_name else None,
                status="completed",
            )
            db.add(enc)
            db.flush()

            # ── 创建 ExamReport 记录（待上传） ──
            report = ExamReport(
                user_id=target_user.id,
                encounter_id=enc.id,
                exam_date=datetime.strptime(exam_date, "%Y-%m-%d"),
                exam_type=exam_type or "年度体检",
                status="待上传",
            )
            db.add(report)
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
            elif id_card_no and not existing_profile.id_card_no:
                existing_profile.id_card_no = id_card_no

            db.commit()

            # 构建结果
            msg_parts = ["已创建体检就诊记录"]
            if is_new_patient:
                msg_parts.append(f"新建患者「{patient_name}」(ID:{target_user.id})")
            else:
                msg_parts.append(f"匹配到已有患者「{target_user.name}」(ID:{target_user.id})")
            if auto_enrolled:
                msg_parts.append("已自动建档")
            msg_parts.append("请上传体检报告图片或PDF进行AI解读")

            return json.dumps({
                "success": True,
                "message": "，".join(msg_parts),
                "encounter_id": enc.id,
                "exam_report_id": report.id,
                "patient_id": target_user.id,
                "is_new_patient": is_new_patient,
                "auto_enrolled": auto_enrolled,
                "__navigation__": True,
                "auto_navigate": True,
                "path": "/report-interpret",
                "title": "体检报告AI解读",
                "reason": "请上传体检报告图片（JPG/PNG）或PDF文件",
                "params": {
                    "patient_id": target_user.id,
                    "exam_report_id": report.id,
                    "encounter_id": enc.id,
                },
                "__buttons__": [
                    {"label": "上传报告解读", "action": "navigate", "path": "/report-interpret",
                     "params": {"patient_id": target_user.id, "exam_report_id": report.id}},
                    {"label": "查看患者档案", "action": "navigate", "path": "/patient-profile",
                     "params": {"patient_id": target_user.id}},
                ],
            }, ensure_ascii=False)

        except Exception as e:
            db.rollback()
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [upload_exam_report]
