"""P1迁移脚本 - 创建新表 + 插入默认预警规则"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from app.database.base import engine, Base, SessionLocal
from app.models import *
from app.models.patient_profile import PatientProfile
from app.models.alert import Alert, AlertRule
from app.models.device import Device
from app.models.follow_up import FollowUpPlan, FollowUpRecord
from app.models.intervention import InterventionPlan, HealthEducation
from app.models.evaluation import ControlRateRecord, Complication


def migrate():
    print("Creating new tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created.")

    db = SessionLocal()
    # 插入默认预警规则
    if db.query(AlertRule).count() == 0:
        rules = [
            AlertRule(metric_type="blood_glucose", condition="gt", threshold_value=16.7, severity="emergency"),
            AlertRule(metric_type="blood_glucose", condition="lt", threshold_value=3.0, severity="emergency"),
            AlertRule(metric_type="blood_glucose", condition="gt", threshold_value=10.0, severity="warning"),
            AlertRule(metric_type="blood_pressure_systolic", condition="gt", threshold_value=180, severity="emergency"),
            AlertRule(metric_type="blood_pressure_systolic", condition="gt", threshold_value=140, severity="warning"),
        ]
        db.add_all(rules)
        db.commit()
        print(f"Inserted {len(rules)} default alert rules.")
    else:
        print("Alert rules already exist, skipping.")
    db.close()


if __name__ == "__main__":
    migrate()
    print("P1 migration complete!")
