"""测试运动记录API"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_add_exercise():
    """记录运动"""
    data = {
        "user_id": USER_ID,
        "exercise_type": "walking",
        "duration": 40,
        "intensity": "medium",
        "blood_glucose_before": 7.2,
        "blood_glucose_after": 6.1,
        "exercise_time": datetime.now().isoformat(),
    }
    r = requests.post(f"{BASE_URL}/exercise", json=data)
    print("记录运动:", r.json())
    assert r.status_code == 200


def test_list_exercise():
    """获取运动记录"""
    r = requests.get(f"{BASE_URL}/exercise/{USER_ID}", params={"days": 7})
    print("运动记录:", r.json())
    assert r.status_code == 200


def test_exercise_analysis():
    """运动分析"""
    r = requests.get(f"{BASE_URL}/exercise/analysis/{USER_ID}", params={"days": 7})
    print("运动分析:", r.json())
    assert r.status_code == 200


if __name__ == "__main__":
    test_add_exercise()
    test_list_exercise()
    test_exercise_analysis()
    print("\n✅ 所有运动记录测试通过")
