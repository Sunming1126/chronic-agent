"""测试用药管理API"""
import requests

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_add_medication():
    """添加药物"""
    data = {
        "user_id": USER_ID,
        "name": "格列齐特",
        "dosage": "30mg",
        "frequency": "每日一次",
        "time_slots": ["08:00"],
        "purpose": "降血糖",
        "side_effects": "低血糖风险"
    }
    r = requests.post(f"{BASE_URL}/medication", json=data)
    print("添加药物:", r.json())
    assert r.status_code == 200
    return r.json()["data"]["id"]


def test_list_medications():
    """获取用户药物列表"""
    r = requests.get(f"{BASE_URL}/medication/{USER_ID}")
    print("药物列表:", r.json())
    assert r.status_code == 200
    return r.json()


def test_medication_log(medication_id):
    """记录服药打卡"""
    data = {
        "user_id": USER_ID,
        "medication_id": medication_id,
        "status": "taken"
    }
    r = requests.post(f"{BASE_URL}/medication/log", json=data)
    print("服药打卡:", r.json())
    assert r.status_code == 200


def test_get_logs():
    """获取服药记录"""
    r = requests.get(f"{BASE_URL}/medication/log/{USER_ID}", params={"days": 7})
    print("服药记录:", r.json())
    assert r.status_code == 200


def test_adherence():
    """用药依从性"""
    r = requests.get(f"{BASE_URL}/medication/adherence/{USER_ID}", params={"days": 7})
    print("依从性:", r.json())
    assert r.status_code == 200


def test_deactivate(medication_id):
    """停用药物"""
    r = requests.delete(f"{BASE_URL}/medication/{medication_id}")
    print("停用药物:", r.json())
    assert r.status_code == 200


if __name__ == "__main__":
    med_id = test_add_medication()
    test_list_medications()
    test_medication_log(med_id)
    test_get_logs()
    test_adherence()
    test_deactivate(med_id)
    print("\n✅ 所有用药管理测试通过")
