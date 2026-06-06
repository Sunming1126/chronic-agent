"""数据迁移脚本：将 User.patient_source 转为 Encounter 就诊记录

用法：
    cd backend
    python migrate_encounter.py

安全说明：
    - 此脚本只新增数据，不删除任何现有数据
    - User.patient_source 字段保留不动，待验证后手动清理
    - 可重复执行：会跳过已有 Encounter 的用户
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime
from app.database.base import SessionLocal, init_db
from app.models.user import User
from app.models.encounter import Encounter
from app.models.patient_profile import PatientProfile
from app.models.followup_task import FollowUpTaskItem
from app.models.follow_up import FollowUpRecord

def migrate():
    init_db()
    db = SessionLocal()

    try:
        # 1. 为有 patient_source 的 User 创建 Encounter 记录
        users_with_source = db.query(User).filter(User.patient_source.isnot(None)).all()
        print(f"[1/3] 找到 {len(users_with_source)} 个有 patient_source 的患者")

        created_count = 0
        skipped_count = 0
        encounter_map = {}  # user_id -> encounter_id

        for user in users_with_source:
            # 检查是否已有对应类型的 Encounter
            existing = db.query(Encounter).filter(
                Encounter.user_id == user.id,
                Encounter.encounter_type == user.patient_source,
            ).first()

            if existing:
                encounter_map[user.id] = existing.id
                skipped_count += 1
                continue

            enc = Encounter(
                user_id=user.id,
                encounter_type=user.patient_source,
                encounter_date=user.diagnosis_date or user.created_at or datetime.now(),
                summary=f"从 patient_source={user.patient_source} 迁移",
                status="completed",
            )
            db.add(enc)
            db.flush()
            encounter_map[user.id] = enc.id
            created_count += 1

        print(f"    -> 新建 {created_count} 条 Encounter，跳过 {skipped_count} 条已存在")

        # 2. 回填 FollowUpTaskItem.encounter_id
        tasks = db.query(FollowUpTaskItem).filter(
            FollowUpTaskItem.encounter_id.is_(None),
            FollowUpTaskItem.patient_id.in_(encounter_map.keys()),
        ).all()
        task_updated = 0
        for task in tasks:
            if task.patient_id in encounter_map:
                task.encounter_id = encounter_map[task.patient_id]
                task_updated += 1
        print(f"[2/3] 回填 {task_updated} 条 FollowUpTaskItem.encounter_id")

        # 3. 回填 FollowUpRecord.encounter_id
        records = db.query(FollowUpRecord).filter(
            FollowUpRecord.encounter_id.is_(None),
            FollowUpRecord.user_id.in_(encounter_map.keys()),
        ).all()
        record_updated = 0
        for rec in records:
            if rec.user_id in encounter_map:
                rec.encounter_id = encounter_map[rec.user_id]
                record_updated += 1
        print(f"[3/3] 回填 {record_updated} 条 FollowUpRecord.encounter_id")

        db.commit()
        print(f"\n迁移完成！")
        print(f"  - Encounter 新建: {created_count}")
        print(f"  - TaskItem 回填: {task_updated}")
        print(f"  - Record 回填: {record_updated}")
        print(f"\n注意: User.patient_source 字段未删除，验证无误后可手动移除")

    except Exception as e:
        db.rollback()
        print(f"迁移失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
