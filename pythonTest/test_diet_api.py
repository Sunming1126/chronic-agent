"""测试饮食记录API"""
import requests
from datetime import datetime

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_add_diet():
    """记录饮食"""
    data = {
        "user_id": USER_ID,
        "meal_type": "lunch",
        "food_items": [
            {"name": "杂粮饭", "amount": "150g", "calories": 170, "carbs": 36, "protein": 4, "fat": 1},
            {"name": "清蒸鱼", "amount": "100g", "calories": 120, "carbs": 0, "protein": 22, "fat": 3},
        ],
        "meal_time": datetime.now().isoformat(),
        "notes": "午餐"
    }
    r = requests.post(f"{BASE_URL}/diet", json=data)
    print("记录饮食:", r.json())
    assert r.status_code == 200


def test_list_diet():
    """获取饮食记录"""
    r = requests.get(f"{BASE_URL}/diet/{USER_ID}", params={"days": 7})
    print("饮食记录:", r.json())
    assert r.status_code == 200


def test_diet_analysis():
    """饮食分析"""
    r = requests.get(f"{BASE_URL}/diet/analysis/{USER_ID}", params={"days": 7})
    print("饮食分析:", r.json())
    assert r.status_code == 200


if __name__ == "__main__":
    test_add_diet()
    test_list_diet()
    test_diet_analysis()
    print("\n✅ 所有饮食记录测试通过")
