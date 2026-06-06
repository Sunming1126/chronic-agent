"""测试健康报告API"""
import requests

BASE_URL = "http://localhost:8000/api"
USER_ID = 1


def test_generate_weekly():
    """生成周报"""
    r = requests.post(f"{BASE_URL}/report/generate/{USER_ID}", params={"report_type": "weekly"})
    print("生成周报:", r.json())
    assert r.status_code == 200
    return r.json()["data"]["id"]


def test_generate_monthly():
    """生成月报"""
    r = requests.post(f"{BASE_URL}/report/generate/{USER_ID}", params={"report_type": "monthly"})
    print("生成月报:", r.json())
    assert r.status_code == 200


def test_list_reports():
    """获取报告列表"""
    r = requests.get(f"{BASE_URL}/report/{USER_ID}")
    print("报告列表:", r.json())
    assert r.status_code == 200


def test_report_detail(report_id):
    """获取报告详情"""
    r = requests.get(f"{BASE_URL}/report/detail/{report_id}")
    print("报告详情:", r.json())
    assert r.status_code == 200


if __name__ == "__main__":
    report_id = test_generate_weekly()
    test_generate_monthly()
    test_list_reports()
    test_report_detail(report_id)
    print("\n✅ 所有健康报告测试通过")
