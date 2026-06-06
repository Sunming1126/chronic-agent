"""患者 Excel 导入服务"""

import io
import re
from typing import List, Dict, Tuple
from datetime import datetime

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# 模板列定义
TEMPLATE_COLUMNS = [
    ("姓名", 15, True),
    ("性别", 8, False),
    ("年龄", 8, False),
    ("手机号", 16, True),
    ("身份证号", 22, False),
    ("疾病类型", 18, False),
    ("管理级别", 12, False),
    ("确诊日期", 14, False),
]

DISEASE_MAP = {
    "糖尿病": "diabetes",
    "高血压": "hypertension",
    "糖尿病+高血压": "both",
    "合并": "both",
}

LEVEL_OPTIONS = ["一级", "二级", "三级"]


def generate_import_template(source: str) -> io.BytesIO:
    """生成带表头+示例行+数据验证的 .xlsx 模板"""
    wb = Workbook()
    ws = wb.active
    source_label = {"outpatient": "门诊", "inpatient": "住院"}.get(source, source)
    ws.title = f"{source_label}患者导入模板"

    # 表头样式
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="409EFF", end_color="409EFF", fill_type="solid")
    header_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    # 写入表头
    for col_idx, (name, width, required) in enumerate(TEMPLATE_COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=f"{'*' if required else ''}{name}")
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
        cell.border = thin_border
        ws.column_dimensions[cell.column_letter].width = width

    # 示例行
    example = ["张三", "男", 55, "13800138000", "110101196801011234", "糖尿病", "二级", "2023-06-15"]
    for col_idx, val in enumerate(example, 1):
        cell = ws.cell(row=2, column=col_idx, value=val)
        cell.font = Font(color="999999")
        cell.border = thin_border

    # 数据验证
    gender_dv = DataValidation(type="list", formula1='"男,女"', allow_blank=True)
    gender_dv.error = "请选择 男 或 女"
    ws.add_data_validation(gender_dv)
    gender_dv.add("B2:B5000")

    disease_dv = DataValidation(type="list", formula1='"糖尿病,高血压,糖尿病+高血压"', allow_blank=True)
    ws.add_data_validation(disease_dv)
    disease_dv.add("F2:F5000")

    level_dv = DataValidation(type="list", formula1='"一级,二级,三级"', allow_blank=True)
    ws.add_data_validation(level_dv)
    level_dv.add("G2:G5000")

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def parse_patient_excel(file_bytes: bytes, source: str) -> Tuple[List[Dict], List[str]]:
    """解析 Excel 文件，返回 (valid_records, errors)"""
    wb = load_workbook(io.BytesIO(file_bytes), read_only=True)
    ws = wb.active

    records: List[Dict] = []
    errors: List[str] = []

    phone_re = re.compile(r"^1[3-9]\d{9}$")
    prefix = "OP" if source == "outpatient" else "IP"

    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not row or not any(row):
            continue

        name = str(row[0] or "").strip()
        gender = str(row[1] or "").strip() if len(row) > 1 else ""
        age_raw = row[2] if len(row) > 2 else None
        phone = str(row[3] or "").strip() if len(row) > 3 else ""
        id_card = str(row[4] or "").strip() if len(row) > 4 else ""
        disease_label = str(row[5] or "").strip() if len(row) > 5 else ""
        mgmt_level = str(row[6] or "").strip() if len(row) > 6 else ""
        diag_date_raw = row[7] if len(row) > 7 else None

        # 校验必填
        if not name:
            errors.append(f"第{row_idx}行: 姓名不能为空")
            continue
        if not phone:
            errors.append(f"第{row_idx}行: 手机号不能为空")
            continue
        if not phone_re.match(phone):
            errors.append(f"第{row_idx}行: 手机号格式不正确 ({phone})")
            continue

        # 年龄
        age = None
        if age_raw is not None:
            try:
                age = int(age_raw)
            except (ValueError, TypeError):
                pass

        # 疾病类型
        disease_type = DISEASE_MAP.get(disease_label, "diabetes")

        # 确诊日期
        diagnosis_date = None
        if diag_date_raw:
            if isinstance(diag_date_raw, datetime):
                diagnosis_date = diag_date_raw
            else:
                try:
                    diagnosis_date = datetime.strptime(str(diag_date_raw).strip(), "%Y-%m-%d")
                except ValueError:
                    pass

        username = f"{prefix}-{phone}"

        records.append({
            "username": username,
            "name": name,
            "gender": gender or None,
            "age": age,
            "phone": phone,
            "disease_type": disease_type,
            "patient_source": source,
            "id_card_no": id_card or None,
            "management_level": mgmt_level or None,
            "diagnosis_date": diagnosis_date,
        })

    return records, errors
