"""测试Dashboard聚合API"""
import requests

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_dashboard():
    """Dashboard数据"""
    r = requests.get(f"{BASE_URL}/dashboard/{USER_ID}")
    data = r.json()
    print("Dashboard数据:", data)
    assert r.status_code == 200
    assert "stats" in data["data"]
    assert "glucose_chart" in data["data"]
    assert "bp_chart" in data["data"]


def test_risk_assessment():
    """风险评估"""
    r = requests.get(f"{BASE_URL}/risk-assessment/{USER_ID}")
    data = r.json()
    print("风险评估:", data)
    assert r.status_code == 200
    assert "overall_score" in data["data"]
    assert "risk_level" in data["data"]
    assert "details" in data["data"]


if __name__ == "__main__":
    test_dashboard()
    test_risk_assessment()
    print("\n✅ 所有Dashboard测试通过")
