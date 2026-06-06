"""系统管理工具 - 人口统计与系统用户查询"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def get_population_stats() -> str:
        """
        获取患者群体统计数据，用于管理层面的数据概览

        返回: 患者总数、疾病分布、风险等级分布等
        """
        try:
            from ...models import User, PatientProfile, Alert
            from ...models.user import DiseaseType
            total_patients = db.query(User).count()

            diabetes_count = db.query(User).filter(User.disease_type.in_([DiseaseType.DIABETES, DiseaseType.BOTH])).count()
            hypertension_count = db.query(User).filter(User.disease_type.in_([DiseaseType.HYPERTENSION, DiseaseType.BOTH])).count()

            profiles = db.query(PatientProfile).all()
            risk_dist = {}
            for p in profiles:
                level = p.risk_level or "unknown"
                risk_dist[level] = risk_dist.get(level, 0) + 1

            active_alerts = db.query(Alert).filter(Alert.is_handled == False).count()

            return json.dumps({
                "total_patients": total_patients,
                "disease_distribution": {
                    "diabetes": diabetes_count,
                    "hypertension": hypertension_count,
                },
                "risk_level_distribution": risk_dist,
                "active_alerts": active_alerts,
                "profiles_count": len(profiles),
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def manage_sys_users(
        action: str,
        keyword: Optional[str] = None,
        user_id_param: Optional[int] = None,
    ) -> str:
        """
        查询系统用户列表（医生/护士/管理员等），用于查看团队成员

        参数:
        - action: 操作（list-查询用户列表, detail-查看用户详情）
        - keyword: 搜索关键词（按用户名或姓名模糊搜索）
        - user_id_param: 用户ID（查看详情时使用）

        返回: 系统用户列表或详情
        """
        try:
            from ...models import SysUser
            if action == "list":
                query = db.query(SysUser).filter(SysUser.status == 1)
                if keyword:
                    query = query.filter(
                        SysUser.username.contains(keyword) | SysUser.name.contains(keyword)
                    )
                users = query.all()
                result = []
                for u in users:
                    result.append({
                        "id": u.id,
                        "username": u.username,
                        "name": u.name,
                        "phone": u.phone,
                        "email": u.email,
                        "roles": [r.name for r in u.roles],
                    })
                return json.dumps({"count": len(result), "data": result}, ensure_ascii=False)

            elif action == "detail":
                if not user_id_param:
                    return json.dumps({"error": "查看详情需要 user_id_param"}, ensure_ascii=False)
                u = db.query(SysUser).filter(SysUser.id == user_id_param).first()
                if not u:
                    return json.dumps({"error": "用户不存在"}, ensure_ascii=False)
                return json.dumps({
                    "id": u.id,
                    "username": u.username,
                    "name": u.name,
                    "phone": u.phone,
                    "email": u.email,
                    "roles": [{"code": r.code, "name": r.name} for r in u.roles],
                    "status": u.status,
                    "created_at": u.created_at.strftime("%Y-%m-%d %H:%M") if u.created_at else None,
                }, ensure_ascii=False)

            else:
                return json.dumps({"error": f"不支持的操作: {action}"}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [get_population_stats, manage_sys_users]
