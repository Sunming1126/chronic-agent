"""绩效统计工具"""

from langchain.tools import tool
from typing import Optional
import json


def register(db, user_id):
    @tool
    def query_performance_metrics(
        staff_id: int = None,
        period_type: str = "monthly",
    ) -> str:
        """查询绩效指标。可查单个员工或所有员工。period_type: daily/weekly/monthly/quarterly。"""
        try:
            from ...models.performance import PerformanceMetric
            query = db.query(PerformanceMetric).filter(PerformanceMetric.period_type == period_type)
            if staff_id:
                query = query.filter(PerformanceMetric.staff_id == staff_id)
            metrics = query.order_by(PerformanceMetric.period_start.desc()).limit(10).all()
            result = [{
                "staff_id": m.staff_id,
                "period": f"{m.period_start.strftime('%Y-%m-%d')}~{m.period_end.strftime('%Y-%m-%d')}",
                "completion_rate": m.followup_completion_rate,
                "overall_score": m.overall_score,
                "ranking": m.ranking,
            } for m in metrics]
            return json.dumps({"metrics": result}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    @tool
    def generate_performance_report(period_type: str = "monthly") -> str:
        """生成绩效报告摘要，包括排名前5和需关注的员工。"""
        try:
            from ...models.performance import PerformanceMetric
            from sqlalchemy import func as sa_func
            latest = db.query(sa_func.max(PerformanceMetric.period_start)).filter(
                PerformanceMetric.period_type == period_type
            ).scalar()
            if not latest:
                return json.dumps({"message": "暂无绩效数据"}, ensure_ascii=False)
            metrics = db.query(PerformanceMetric).filter(
                PerformanceMetric.period_type == period_type,
                PerformanceMetric.period_start == latest,
            ).order_by(PerformanceMetric.overall_score.desc()).all()
            top5 = [{"staff_id": m.staff_id, "score": m.overall_score, "ranking": m.ranking} for m in metrics[:5]]
            low_performers = [{"staff_id": m.staff_id, "score": m.overall_score, "completion_rate": m.followup_completion_rate} for m in metrics if m.overall_score and m.overall_score < 60]
            return json.dumps({
                "period": period_type,
                "total_staff": len(metrics),
                "top5": top5,
                "low_performers": low_performers,
                "avg_score": round(sum(m.overall_score or 0 for m in metrics) / len(metrics), 1) if metrics else 0,
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)

    return [query_performance_metrics, generate_performance_report]
