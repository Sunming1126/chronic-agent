"""测试Agent新工具调用（通过Chat API模拟）"""
import requests

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def send_message(message):
    """发送消息到AI"""
    data = {"message": message, "user_id": USER_ID}
    r = requests.post(f"{BASE_URL}/chat", json=data)
    print(f"\n用户: {message}")
    print(f"AI: {r.json().get('response', r.json())}")
    return r.json()


def test_medication_tools():
    """测试用药管理工具"""
    send_message("我现在在吃什么药？")
    send_message("帮我添加一个药物：阿卡波糖，50mg，每日三次，餐前服用，降血糖用")
    send_message("我的用药依从性怎么样？")


def test_diet_tools():
    """测试饮食工具"""
    send_message("帮我记录今天午餐：杂粮饭150g(170卡)、清蒸鱼100g(120卡)、炒青菜200g(60卡)")
    send_message("分析一下我最近的饮食情况")


def test_exercise_tools():
    """测试运动工具"""
    send_message("我今天快走了45分钟，运动前血糖7.5，运动后6.2")
    send_message("分析一下我最近运动对血糖的影响")


def test_report_tools():
    """测试报告工具"""
    send_message("帮我生成一份健康周报")


def test_goal_tools():
    """测试目标工具"""
    send_message("帮我创建一个目标：每周运动150分钟")
    send_message("查看我的健康目标进度")


def test_risk_tools():
    """测试风险评估工具"""
    send_message("评估一下我的健康风险")


if __name__ == "__main__":
    print("=" * 60)
    print("测试Agent新工具调用")
    print("=" * 60)

    print("\n--- 测试用药管理 ---")
    test_medication_tools()

    print("\n--- 测试饮食管理 ---")
    test_diet_tools()

    print("\n--- 测试运动管理 ---")
    test_exercise_tools()

    print("\n--- 测试健康报告 ---")
    test_report_tools()

    print("\n--- 测试健康目标 ---")
    test_goal_tools()

    print("\n--- 测试风险评估 ---")
    test_risk_tools()

    print("\n✅ Agent工具测试完成")
