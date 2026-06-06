"""测试健康目标API"""
import requests

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_create_goal():
    """创建目标"""
    data = {
        "user_id": USER_ID,
        "category": "blood_glucose",
        "title": "空腹血糖控制在6.5以下",
        "target_value": "<6.5",
        "unit": "mmol/L"
    }
    r = requests.post(f"{BASE_URL}/goal", json=data)
    print("创建目标:", r.json())
    assert r.status_code == 200
    return r.json()["data"]["id"]


def test_list_goals():
    """获取目标列表"""
    r = requests.get(f"{BASE_URL}/goal/{USER_ID}")
    print("目标列表:", r.json())
    assert r.status_code == 200


def test_update_goal(goal_id):
    """更新目标"""
    data = {"current_value": "6.8", "progress": 50}
    r = requests.put(f"{BASE_URL}/goal/{goal_id}", json=data)
    print("更新目标:", r.json())
    assert r.status_code == 200


def test_goal_progress():
    """目标进度汇总"""
    r = requests.get(f"{BASE_URL}/goal/progress/{USER_ID}")
    print("进度汇总:", r.json())
    assert r.status_code == 200


if __name__ == "__main__":
    goal_id = test_create_goal()
    test_list_goals()
    test_update_goal(goal_id)
    test_goal_progress()
    print("\n✅ 所有健康目标测试通过")
