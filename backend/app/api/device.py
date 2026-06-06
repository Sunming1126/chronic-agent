"""设备管理API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from ..database.base import get_db
from ..models.device import Device
from ..models import BloodGlucose, BloodPressure, Weight, ExerciseRecord
from ..models.health_data import MeasurementType

router = APIRouter(prefix="/api/device", tags=["设备管理"])


# --- Pydantic 模型 ---

class DeviceBindRequest(BaseModel):
    user_id: int
    device_type: str
    device_name: str
    device_sn: str
    brand: Optional[str] = None

class DeviceDataUpload(BaseModel):
    device_sn: str
    data_type: str  # blood_glucose / blood_pressure / weight / exercise
    value: Optional[float] = None
    systolic: Optional[int] = None
    diastolic: Optional[int] = None
    heart_rate: Optional[int] = None
    measurement_type: Optional[str] = "random"
    measured_at: Optional[datetime] = None
    notes: Optional[str] = None
    # 运动数据字段
    steps: Optional[int] = None
    calories: Optional[float] = None
    duration: Optional[int] = None  # 分钟


# --- 辅助函数 ---

def _device_to_dict(d: Device) -> dict:
    return {
        "id": d.id,
        "user_id": d.user_id,
        "device_type": d.device_type,
        "device_name": d.device_name,
        "device_sn": d.device_sn,
        "brand": d.brand,
        "status": d.status,
        "last_sync_at": d.last_sync_at.strftime("%Y-%m-%d %H:%M:%S") if d.last_sync_at else None,
        "bind_at": d.bind_at.strftime("%Y-%m-%d %H:%M:%S") if d.bind_at else None,
        "created_at": d.created_at.strftime("%Y-%m-%d %H:%M:%S") if d.created_at else None,
    }


# --- API 路由 ---

@router.post("/bind")
def bind_device(data: DeviceBindRequest, db: Session = Depends(get_db)):
    """绑定设备"""
    existing = db.query(Device).filter(Device.device_sn == data.device_sn).first()
    if existing and existing.status == "bound":
        raise HTTPException(status_code=400, detail="该设备序列号已被绑定")

    if existing:
        existing.user_id = data.user_id
        existing.device_type = data.device_type
        existing.device_name = data.device_name
        existing.brand = data.brand
        existing.status = "bound"
        existing.bind_at = datetime.now()
        db.commit()
        db.refresh(existing)
        return {"success": True, "data": _device_to_dict(existing)}

    device = Device(
        user_id=data.user_id,
        device_type=data.device_type,
        device_name=data.device_name,
        device_sn=data.device_sn,
        brand=data.brand,
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return {"success": True, "data": _device_to_dict(device)}


@router.get("/{user_id}")
def get_devices(user_id: int, db: Session = Depends(get_db)):
    """获取用户绑定的设备列表"""
    devices = db.query(Device).filter(
        Device.user_id == user_id, Device.status == "bound"
    ).order_by(desc(Device.bind_at)).all()
    return {"data": [_device_to_dict(d) for d in devices]}


@router.delete("/{device_id}")
def unbind_device(device_id: int, db: Session = Depends(get_db)):
    """解绑设备"""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="设备不存在")
    device.status = "unbound"
    db.commit()
    return {"success": True, "message": f"已解绑设备：{device.device_name}"}


@router.post("/data")
def upload_device_data(data: DeviceDataUpload, db: Session = Depends(get_db)):
    """上传设备数据：查找设备 -> 写入健康数据 -> 触发预警检查"""
    device = db.query(Device).filter(Device.device_sn == data.device_sn, Device.status == "bound").first()
    if not device:
        raise HTTPException(status_code=404, detail="未找到已绑定的设备")

    measured_at = data.measured_at or datetime.now()
    record = None

    if data.data_type == "blood_glucose":
        if data.value is None:
            raise HTTPException(status_code=400, detail="血糖数据需要value字段")
        record = BloodGlucose(
            user_id=device.user_id,
            value=data.value,
            measurement_type=MeasurementType(data.measurement_type),
            measured_at=measured_at,
            notes=data.notes,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        from ..services.alert_engine import check_and_create_alerts
        check_and_create_alerts(db, device.user_id, "blood_glucose", data.value, record.id)

    elif data.data_type == "blood_pressure":
        if data.systolic is None or data.diastolic is None:
            raise HTTPException(status_code=400, detail="血压数据需要systolic和diastolic字段")
        record = BloodPressure(
            user_id=device.user_id,
            systolic=data.systolic,
            diastolic=data.diastolic,
            heart_rate=data.heart_rate,
            measured_at=measured_at,
            notes=data.notes,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        from ..services.alert_engine import check_and_create_alerts
        check_and_create_alerts(db, device.user_id, "blood_pressure_systolic", data.systolic, record.id)

    elif data.data_type == "weight":
        if data.value is None:
            raise HTTPException(status_code=400, detail="体重数据需要value字段")
        record = Weight(
            user_id=device.user_id,
            value=data.value,
            measured_at=measured_at,
            notes=data.notes,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

    elif data.data_type == "exercise":
        record = ExerciseRecord(
            user_id=device.user_id,
            exercise_type="walking",
            duration=data.duration or 30,
            intensity="moderate",
            calories_burned=data.calories,
            exercise_time=measured_at,
            notes=f"设备自动上传 步数:{data.steps or 0}",
        )
        db.add(record)
        db.commit()
        db.refresh(record)

    else:
        raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data.data_type}")

    # 更新设备最后同步时间
    device.last_sync_at = datetime.now()
    db.commit()

    return {"success": True, "message": f"设备数据已上传", "record_id": record.id if record else None}
