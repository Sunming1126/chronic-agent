"""模拟设备数据上传脚本"""
import requests, random, argparse
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:8000/api"

def simulate_glucometer(device_sn: str, days: int = 7):
    readings = []
    for d in range(days, 0, -1):
        dt = datetime.now() - timedelta(days=d)
        readings.append({"value": round(random.uniform(4.5, 8.5), 1), "measured_at": dt.replace(hour=7, minute=0).isoformat(), "extra": {"type": "fasting"}})
        readings.append({"value": round(random.uniform(6.0, 12.0), 1), "measured_at": dt.replace(hour=10, minute=0).isoformat(), "extra": {"type": "after_meal"}})
    resp = requests.post(f"{BASE_URL}/device/data", json={"device_sn": device_sn, "data_type": "blood_glucose", "readings": readings})
    print(f"血糖仪: {resp.json()}")

def simulate_bp_monitor(device_sn: str, days: int = 7):
    readings = []
    for d in range(days, 0, -1):
        dt = datetime.now() - timedelta(days=d)
        for hour in [7, 20]:
            readings.append({"systolic": random.randint(115, 150), "diastolic": random.randint(70, 95), "heart_rate": random.randint(60, 90), "measured_at": dt.replace(hour=hour, minute=0).isoformat()})
    resp = requests.post(f"{BASE_URL}/device/data", json={"device_sn": device_sn, "data_type": "blood_pressure", "readings": readings})
    print(f"血压计: {resp.json()}")

def simulate_weight_scale(device_sn: str, days: int = 7):
    base_weight = 73.0
    readings = []
    for d in range(days, 0, -1):
        dt = datetime.now() - timedelta(days=d)
        readings.append({"value": round(base_weight + random.uniform(-0.5, 0.5), 1), "measured_at": dt.replace(hour=7, minute=30).isoformat()})
    resp = requests.post(f"{BASE_URL}/device/data", json={"device_sn": device_sn, "data_type": "weight", "readings": readings})
    print(f"体重秤: {resp.json()}")

def bind_devices(user_id: int = 1):
    devices = [
        {"user_id": user_id, "device_type": "glucometer", "device_name": "三诺血糖仪GA-6", "device_sn": "SN-GLU-001", "brand": "三诺"},
        {"user_id": user_id, "device_type": "bp_monitor", "device_name": "欧姆龙血压计HEM-7121", "device_sn": "SN-BP-001", "brand": "欧姆龙"},
        {"user_id": user_id, "device_type": "weight_scale", "device_name": "小米体重秤2", "device_sn": "SN-WS-001", "brand": "小米"},
    ]
    for d in devices:
        resp = requests.post(f"{BASE_URL}/device/bind", json=d)
        print(f"绑定 {d['device_name']}: {resp.json().get('success', resp.json())}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="模拟设备数据上传")
    parser.add_argument("--days", type=int, default=7, help="模拟天数")
    parser.add_argument("--bind", action="store_true", help="先绑定设备")
    args = parser.parse_args()
    if args.bind:
        bind_devices()
    simulate_glucometer("SN-GLU-001", args.days)
    simulate_bp_monitor("SN-BP-001", args.days)
    simulate_weight_scale("SN-WS-001", args.days)
    print("模拟完成！")
