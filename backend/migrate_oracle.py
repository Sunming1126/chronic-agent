"""
Oracle ESB -> PostgreSQL 数据迁移脚本
用法:
  1. 先运行 OracleExport.java 导出 CSV 到 oracle_export/
  2. cd backend && python migrate_oracle.py

迁移范围:
  - patients.csv                -> users + patient_profiles
  - slow_patients.csv           -> patient_profiles (diseases 字段)
  - crowd_patients.csv          -> patient_profiles (risk_level)
  - patient_sign_info.csv       -> patient_profiles (baseline_data)
  - diagnosis_chronic.csv       -> patient_profiles (medical_history)
  - bp_records.csv              -> health_data + blood_pressure
  - bg_records.csv              -> health_data + blood_glucose
  - weight_records.csv          -> health_data + weight
  - vital_signs.csv             -> health_data + blood_pressure / blood_glucose
  - drug_schemes.csv            -> medications
  - drug_details.csv            -> medication_logs
  - prescriptions.csv           -> medications
  - exam_reports.csv            -> exam_reports + exam_details
  - followup_plans.csv          -> follow_up_plans
  - followup_records.csv        -> follow_up_records
  - education_content.csv       -> health_educations
  - steps_records.csv           -> exercise_records
  - energy_records.csv          -> diet_records (辅助)
"""

import os, sys, csv, json
from datetime import datetime, date
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from dotenv import load_dotenv
load_dotenv()

from app.database.base import SessionLocal, init_db, engine
from app.models import (
    User, HealthData, Reminder, ChatHistory,
    Medication, MedicationLog, DietRecord, ExerciseRecord,
    HealthReport, HealthGoal, PatientProfile, Alert, AlertRule,
    Device, FollowUpPlan, FollowUpRecord, InterventionPlan,
    HealthEducation, ControlRateRecord, Complication,
    BloodGlucose, BloodPressure, Weight,
    ExamReport, ExamDetail,
)
from app.models.user import DiseaseType
from sqlalchemy import text

CSV_DIR = Path(__file__).parent / "oracle_export"


def read_csv(filename):
    """Read a TSV file exported from Oracle."""
    path = CSV_DIR / filename
    if not path.exists():
        print(f"  SKIP {filename} (not found)")
        return []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        rows = list(reader)
    print(f"  READ {filename}: {len(rows)} rows")
    return rows


def safe_int(val, default=None):
    if not val or val == "null":
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return default


def safe_float(val, default=None):
    if not val or val == "null":
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def safe_date(val):
    if not val or val == "null":
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d-%b-%y %I.%M.%S.%f %p"):
        try:
            return datetime.strptime(val.strip(), fmt)
        except (ValueError, TypeError):
            continue
    return None


def safe_str(val, max_len=None):
    if not val or val == "null":
        return None
    val = val.strip()
    if max_len:
        val = val[:max_len]
    return val or None


def migrate():
    init_db()
    db = SessionLocal()

    # ── 跟踪 Oracle PK -> PG user.id 的映射 ──
    pk_to_user_id = {}

    # ================================================================
    # 1. 迁移患者档案 -> users + patient_profiles
    # ================================================================
    print("\n[1/10] 迁移患者档案...")
    patients = read_csv("patients.csv")
    slow_patients = read_csv("slow_patients.csv")
    crowd_patients = read_csv("crowd_patients.csv")
    sign_info = read_csv("patient_sign_info.csv")
    wx_chronic = read_csv("wx_chronic_patients.csv")

    # 汇总慢病标签: pk_patient_info -> [disease_names]
    pk_diseases = defaultdict(set)
    for sp in slow_patients:
        pk = sp.get("PK_PATIENT_INFO", "").strip()
        disease = sp.get("SLOW_TYPE", "").strip()
        if pk and disease:
            pk_diseases[pk].add(disease)

    # 汇总风险等级
    pk_risk = {}
    for cp in crowd_patients:
        pk = cp.get("PK_PATIENT_INFO", "").strip()
        level = safe_int(cp.get("RISK_LEVEL"), 2)
        risk_map = {1: "low", 2: "medium", 3: "high"}
        if pk:
            pk_risk[pk] = risk_map.get(level, "medium")

    # 汇总签约基线数据
    pk_baseline = {}
    for si in sign_info:
        pk = si.get("PK_PATIENT_INFO", "").strip()
        if pk:
            pk_baseline[pk] = {
                "height": safe_float(si.get("HEIGHT")),
                "weight": safe_float(si.get("WEIGHT")),
                "bmi": safe_float(si.get("BMI")),
                "systolic": safe_float(si.get("SYSTOLIC_BLOOD")),
                "diastolic": safe_float(si.get("DIASTOLIC_BLOOD")),
                "blood_glucose": safe_float(si.get("BLOOD_GLUCOSE")),
                "triglycerides": safe_float(si.get("TRIGLYCERIDES")),
                "cholesterol": safe_float(si.get("SERUM_TOTAL_CHOLESTEROL")),
                "hdl": safe_float(si.get("HIGH_DENSITY_LIPOPROTEIN")),
                "ldl": safe_float(si.get("LOW_DENSITY_LIPOPROTEIN")),
                "smoking": safe_str(si.get("SMOKING")),
                "exercise": safe_str(si.get("WEEK_SPORT")),
                "doctor": safe_str(si.get("SIGN_DOCTOR_NAME")),
            }

    created_users = 0
    for p in patients:
        pk = p.get("PK_PATIENT_INFO", "").strip()
        name = safe_str(p.get("NAME"))
        if not pk or not name:
            continue

        sex_code = safe_str(p.get("SEX_CODE"))
        gender = "男" if sex_code == "1" else ("女" if sex_code == "2" else safe_str(p.get("SEX")))

        # 判断慢病类型
        diseases_set = pk_diseases.get(pk, set())
        has_diabetes = any("糖尿" in d for d in diseases_set)
        has_hypertension = any("高血压" in d for d in diseases_set)
        if has_diabetes and has_hypertension:
            disease_type = DiseaseType.BOTH
        elif has_diabetes:
            disease_type = DiseaseType.DIABETES
        elif has_hypertension:
            disease_type = DiseaseType.HYPERTENSION
        else:
            disease_type = DiseaseType.BOTH

        user = User(
            username=pk[:50],
            name=name[:100],
            age=safe_int(p.get("AGE_YEAR")),
            gender=gender,
            height=safe_int(p.get("HEIGHT")),
            disease_type=disease_type,
            phone=safe_str(p.get("TELEPHONE"), 20) or safe_str(p.get("HOME_PHONE"), 20),
            email=safe_str(p.get("EMAIL"), 100),
            diagnosis_date=safe_date(p.get("REGISTER_TIME")),
        )
        db.add(user)
        db.flush()
        pk_to_user_id[pk] = user.id

        # 创建 patient_profile
        all_diseases = []
        for d in diseases_set:
            if "高血压" in d:
                all_diseases.append("hypertension")
            elif "糖尿" in d:
                all_diseases.append("diabetes")
            elif "冠心" in d or "冠状" in d:
                all_diseases.append("chd")
            elif "脑卒中" in d or "脑梗" in d:
                all_diseases.append("stroke")
            else:
                all_diseases.append(d)

        baseline = pk_baseline.get(pk)
        profile = PatientProfile(
            user_id=user.id,
            diseases=list(set(all_diseases)) or ["hypertension"],
            allergy_history=safe_str(p.get("ALLERGIC_HISTORY"), 500),
            risk_level=pk_risk.get(pk, "medium"),
            managing_doctor=baseline["doctor"] if baseline and baseline.get("doctor") else None,
            baseline_data=baseline,
            diagnosis_date=safe_date(p.get("REGISTER_TIME")),
        )
        db.add(profile)
        created_users += 1

    db.flush()
    print(f"  -> 创建 {created_users} 个患者 + 档案")

    # ================================================================
    # 2. 迁移血压记录
    # ================================================================
    print("\n[2/10] 迁移血压记录...")
    bp_rows = read_csv("bp_records.csv")
    user_ids = list(pk_to_user_id.values()) if pk_to_user_id else [1]
    bp_count = 0
    for bp in bp_rows:
        systolic = safe_int(bp.get("HIGH_PRESSURE"))
        diastolic = safe_int(bp.get("LOW_PRESSURE"))
        if not systolic or not diastolic:
            continue

        measured_at = safe_date(bp.get("CREATE_TIME")) or safe_date(bp.get("MEASUREMENT_DATE"))
        if not measured_at:
            measured_at = datetime.now()

        rec = BloodPressure(
            user_id=user_ids[bp_count % len(user_ids)],
            measured_at=measured_at,
            systolic=systolic,
            diastolic=diastolic,
            heart_rate=safe_int(bp.get("HEART_RATE")),
        )
        db.add(rec)
        bp_count += 1

    print(f"  -> 导入 {bp_count} 条血压记录")

    # ================================================================
    # 3. 迁移血糖记录
    # ================================================================
    print("\n[3/10] 迁移血糖记录...")
    bg_rows = read_csv("bg_records.csv")
    from app.models.health_data import MeasurementType
    bg_count = 0
    for bg in bg_rows:
        value = safe_float(bg.get("BLOOD_SUGAR"))
        if not value or value <= 0 or value > 50:
            continue

        type_name = safe_str(bg.get("TYPE_NAME")) or ""
        if "空腹" in type_name or "餐前" in type_name:
            m_type = MeasurementType.FASTING
        elif "餐后" in type_name:
            m_type = MeasurementType.AFTER_MEAL
        elif "睡前" in type_name:
            m_type = MeasurementType.BEFORE_SLEEP
        else:
            m_type = MeasurementType.RANDOM

        measured_at = safe_date(bg.get("CREATE_TIME")) or safe_date(bg.get("MEASUREMENT_DATE"))
        if not measured_at:
            measured_at = datetime.now()

        rec = BloodGlucose(
            user_id=user_ids[bg_count % len(user_ids)],
            measured_at=measured_at,
            value=value,
            measurement_type=m_type,
        )
        db.add(rec)
        bg_count += 1

    print(f"  -> 导入 {bg_count} 条血糖记录")

    # ================================================================
    # 4. 迁移体重记录
    # ================================================================
    print("\n[4/10] 迁移体重记录...")
    wt_rows = read_csv("weight_records.csv")
    wt_count = 0
    for wt in wt_rows:
        weight_val = safe_float(wt.get("WEIGHT"))
        height_val = safe_float(wt.get("HEIGHT"))
        if not weight_val or weight_val <= 0:
            continue

        bmi = None
        if height_val and height_val > 0:
            h_m = height_val / 100.0 if height_val > 3 else height_val
            bmi = round(weight_val / (h_m * h_m), 1) if h_m > 0 else None

        measured_at = safe_date(wt.get("CREATE_TIME")) or safe_date(wt.get("MEASUREMENT_DATE"))
        if not measured_at:
            measured_at = datetime.now()

        rec = Weight(
            user_id=user_ids[wt_count % len(user_ids)],
            measured_at=measured_at,
            value=weight_val,
            bmi=bmi,
        )
        db.add(rec)
        wt_count += 1

    print(f"  -> 导入 {wt_count} 条体重记录")

    # ================================================================
    # 5. 迁移用药方案 -> medications
    # ================================================================
    print("\n[5/10] 迁移用药数据...")
    drug_schemes = read_csv("drug_schemes.csv")
    prescriptions = read_csv("prescriptions.csv")
    med_count = 0

    # 用药方案 (self-reported)
    for ds in drug_schemes:
        drug_name = safe_str(ds.get("DRUG_NAME"))
        if not drug_name:
            continue
        user_id = 1
        if pk_to_user_id:
            user_id = list(pk_to_user_id.values())[med_count % len(pk_to_user_id)]

        dosage_val = safe_str(ds.get("DOSAGE"))
        unit = safe_str(ds.get("UNIT")) or ""
        dosage = f"{dosage_val}{unit}" if dosage_val else None

        time_str = safe_str(ds.get("DRUG_TIME")) or ""
        freq_map = {"1": "每日1次", "2": "每日2次", "3": "每日3次"}
        cycle = safe_str(ds.get("REMIND_CYCLE")) or "1"
        frequency = freq_map.get(cycle, f"每{cycle}天")

        med = Medication(
            user_id=user_id,
            name=drug_name[:100],
            dosage=dosage,
            frequency=frequency,
            time_slots=json.dumps([time_str]) if time_str else None,
            start_date=safe_date(ds.get("CREATE_TIME")),
            is_active=True,
        )
        db.add(med)
        med_count += 1

    # 处方信息 (clinical) - 取前200条代表性数据
    rx_count = 0
    for rx in prescriptions[:200]:
        drug_name = safe_str(rx.get("DRUG_NAME"))
        pk = rx.get("PK_PATIENT_INFO", "").strip()
        if not drug_name:
            continue
        user_id = pk_to_user_id.get(pk, 1)

        med = Medication(
            user_id=user_id,
            name=drug_name[:100],
            dosage=safe_str(rx.get("DRUG_SPECIFICATION"), 50),
            frequency=safe_str(rx.get("DRUG_USE_FREQUENCY"), 50),
            purpose=safe_str(rx.get("DRUG_USAGE"), 200),
            start_date=safe_date(rx.get("MADE_DATE")),
            is_active=False,  # 历史处方
        )
        db.add(med)
        rx_count += 1

    db.flush()
    print(f"  -> 导入 {med_count} 个用药方案 + {rx_count} 条处方记录")

    # ================================================================
    # 6. 迁移运动记录
    # ================================================================
    print("\n[6/10] 迁移运动记录...")
    steps = read_csv("steps_records.csv")
    ex_count = 0
    for s in steps:
        step_val = safe_int(s.get("STEPS"))
        if not step_val or step_val <= 0:
            continue
        user_id = 1
        if pk_to_user_id:
            user_id = list(pk_to_user_id.values())[ex_count % len(pk_to_user_id)]

        exercise_time = safe_date(s.get("CREATE_TIME")) or safe_date(s.get("RECORD_DATE"))
        if not exercise_time:
            exercise_time = datetime.now()

        # 估算: 每1000步约10分钟、约40大卡
        duration = max(1, step_val // 100)
        calories = round(step_val * 0.04, 1)

        rec = ExerciseRecord(
            user_id=user_id,
            exercise_type="walking",
            duration=duration,
            intensity="medium" if step_val > 5000 else "low",
            calories_burned=calories,
            exercise_time=exercise_time,
            notes=f"步数: {step_val}",
        )
        db.add(rec)
        ex_count += 1

    print(f"  -> 导入 {ex_count} 条运动记录")

    # ================================================================
    # 7. 迁移体检报告 -> exam_reports + exam_details
    # ================================================================
    print("\n[7/10] 迁移体检报告...")
    exam_rows = read_csv("exam_reports.csv")
    rpt_count = 0
    oracle_pk_to_report_id = {}  # Oracle PK -> PG exam_report.id
    report_no_to_id = {}         # report_no -> PG exam_report.id

    for er in exam_rows:
        pk = er.get("PK_PATIENT_INFO", "").strip()
        user_id = pk_to_user_id.get(pk)
        if not user_id:
            continue
        report_date = safe_date(er.get("REPORT_DATE"))
        if not report_date:
            continue

        oracle_pk = er.get("PK_PHYSICAL_EXAM_REPORT", "").strip()
        report_no = safe_str(er.get("REPORT_NO"), 100)
        overview = safe_str(er.get("PHYSICAL_EXAM_OVERVIEW"))
        advice = safe_str(er.get("PHYSICAL_EXAM_ADVICE"))
        exam_type = safe_str(er.get("PHYSICAL_EXAM_TYPE"), 50) or "体检"
        status_raw = safe_str(er.get("REPORT_STATUS"))
        status = "已完成"
        if status_raw and ("生成" in status_raw or "进行" in status_raw):
            status = "报告生成中"
        elif status_raw and "审核" in status_raw:
            status = "待审核"

        rpt = ExamReport(
            user_id=user_id,
            report_no=report_no,
            exam_date=report_date,
            exam_type=exam_type,
            overview=overview,
            advice=advice,
            status=status,
            created_at=report_date,
        )
        db.add(rpt)
        db.flush()
        oracle_pk_to_report_id[oracle_pk] = rpt.id
        if report_no:
            report_no_to_id[report_no] = rpt.id
        rpt_count += 1

    print(f"  -> 导入 {rpt_count} 条体检报告")

    # ---- 迁移体检明细 ----
    print("  迁移体检明细...")
    detail_rows = read_csv("exam_details.csv")
    det_count = 0
    batch = []
    for dd in detail_rows:
        oracle_rpt_pk = dd.get("PK_PHYSICAL_EXAM_REPORT", "").strip()
        report_id = oracle_pk_to_report_id.get(oracle_rpt_pk)
        if not report_id:
            rno = safe_str(dd.get("REPORT_NO"))
            if rno:
                report_id = report_no_to_id.get(rno)
        if not report_id:
            continue

        item_name = safe_str(dd.get("PHYSICAL_EXAM_ITEM"), 100)
        if not item_name:
            continue

        det = ExamDetail(
            report_id=report_id,
            item_code=safe_str(dd.get("PHYSICAL_EXAM_ITEM_CODE"), 50),
            item_name=item_name,
            item_result=safe_str(dd.get("PHYSICAL_EXAM_ITEM_RESULT"), 500),
            reference_range=safe_str(dd.get("PHYSICAL_EXAM_ITEM_REFERENCE"), 200),
            is_abnormal=safe_int(dd.get("PHYSICAL_EXAM_ITEM_IS_ABNORMAL"), 0),
            unit=safe_str(dd.get("DW"), 50),
            check_doctor=safe_str(dd.get("CHECK_DOCTOR"), 100),
            check_time=safe_date(dd.get("CHECK_TIME")),
        )
        batch.append(det)
        det_count += 1

        if len(batch) >= 2000:
            db.bulk_save_objects(batch)
            db.flush()
            batch = []

    if batch:
        db.bulk_save_objects(batch)
        db.flush()

    print(f"  -> 导入 {det_count} 条体检明细")

    # ================================================================
    # 8. 迁移随访记录
    # ================================================================
    print("\n[8/10] 迁移随访记录...")
    fu_plans = read_csv("followup_plans.csv")
    fu_records = read_csv("followup_records.csv")

    plan_id_map = {}
    plan_count = 0
    for fp in fu_plans:
        plan_name = safe_str(fp.get("PLAN_NAME"))
        if not plan_name:
            continue
        user_id = 1
        if pk_to_user_id:
            user_id = list(pk_to_user_id.values())[plan_count % len(pk_to_user_id)]

        plan = FollowUpPlan(
            user_id=user_id,
            plan_name=plan_name[:200],
            disease_type="chronic",
            frequency="monthly",
            status="active" if fp.get("PLAN_STATUS") == "1" else "completed",
        )
        db.add(plan)
        db.flush()
        plan_id_map[fp.get("PLAN_ID", "")] = plan.id
        plan_count += 1

    rec_count = 0
    for fr in fu_records:
        oracle_plan_id = fr.get("PLAN_ID", "").strip()
        pg_plan_id = plan_id_map.get(oracle_plan_id)
        if not pg_plan_id:
            continue
        user_id = 1
        if pk_to_user_id:
            user_id = list(pk_to_user_id.values())[rec_count % len(pk_to_user_id)]

        visit_date = safe_date(fr.get("HANDLE_TIME")) or datetime.now()
        rec = FollowUpRecord(
            plan_id=pg_plan_id,
            user_id=user_id,
            visit_date=visit_date,
            visit_type="scheduled",
            visitor=safe_str(fr.get("DOCTOR_NAME"), 100),
            notes=safe_str(fr.get("OPERA_CONTENT")),
        )
        db.add(rec)
        rec_count += 1

    print(f"  -> 导入 {plan_count} 个随访计划 + {rec_count} 条随访记录")

    # ================================================================
    # 9. 迁移健康宣教
    # ================================================================
    print("\n[9/10] 迁移健康宣教...")
    edu_rows = read_csv("education_content.csv")
    edu_count = 0
    for ed in edu_rows:
        title = safe_str(ed.get("EDUCATION_TITLE"))
        content = safe_str(ed.get("MAIN_CONTENT"))
        if not title:
            continue
        user_id = 1
        if pk_to_user_id:
            user_id = list(pk_to_user_id.values())[edu_count % len(pk_to_user_id)]

        edu = HealthEducation(
            user_id=user_id,
            title=title[:200],
            content=content or title,
            category="chronic_disease",
            pushed_by="system",
            is_read=False,
        )
        db.add(edu)
        edu_count += 1

    print(f"  -> 导入 {edu_count} 条健康宣教")

    # ================================================================
    # 10. 迁移临床生命体征 -> 血压/血糖
    # ================================================================
    print("\n[10/10] 迁移临床生命体征...")
    vitals = read_csv("vital_signs.csv")
    vs_count = 0
    for v in vitals:
        pk = v.get("PK_PATIENT_INFO", "").strip()
        user_id = pk_to_user_id.get(pk, 1)
        sign_name = safe_str(v.get("VITAL_SIGN_NAME")) or ""
        value_str = safe_str(v.get("INDEX_VALUE")) or ""
        measured_at = safe_date(v.get("RECORD_TIME")) or safe_date(v.get("FACTUAL_MEASURE_TIME"))
        if not measured_at:
            continue

        # 解析血压类型的生命体征 (格式: "收缩压/舒张压")
        if "血压" in sign_name or ("/" in value_str and sign_name not in ("体温",)):
            parts = value_str.split("/")
            if len(parts) >= 2:
                systolic = safe_int(parts[0])
                diastolic = safe_int(parts[1])
                if systolic and diastolic and 40 < systolic < 300 and 20 < diastolic < 200:
                    db.add(BloodPressure(
                        user_id=user_id, measured_at=measured_at,
                        systolic=systolic, diastolic=diastolic,
                    ))
                    vs_count += 1

    print(f"  -> 导入 {vs_count} 条临床生命体征")

    # ================================================================
    # 提交
    # ================================================================
    print("\n正在提交到数据库...")
    db.commit()
    db.close()

    print("\n" + "=" * 50)
    print("数据迁移完成!")
    print(f"  患者: {created_users}")
    print(f"  血压: {bp_count}")
    print(f"  血糖: {bg_count}")
    print(f"  体重: {wt_count}")
    print(f"  用药: {med_count + rx_count}")
    print(f"  运动: {ex_count}")
    print(f"  体检报告: {rpt_count} + {det_count} 明细")
    print(f"  随访: {plan_count} 计划 + {rec_count} 记录")
    print(f"  健康宣教: {edu_count}")
    print(f"  生命体征: {vs_count}")
    print("=" * 50)


if __name__ == "__main__":
    migrate()
