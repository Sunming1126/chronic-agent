"""APScheduler 集成 - 定时任务调度服务"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from .scheduled_jobs import (
    check_overdue_follow_ups,
    escalate_unhandled_alerts,
    generate_daily_summaries,
    execute_push_rules,
    patient_self_management,
)


class SchedulerService:
    """调度服务"""

    def __init__(self):
        self.scheduler: AsyncIOScheduler = None

    def start(self):
        """启动调度器并注册所有定时任务"""
        self.scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
        self._register_jobs()
        self.scheduler.start()
        print("[Scheduler] started with jobs:")
        for job in self.scheduler.get_jobs():
            print(f"  - {job.id}: {job.trigger}")

    def shutdown(self):
        """关闭调度器"""
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            print("[Scheduler] shutdown")

    def _register_jobs(self):
        """注册所有定时任务"""
        # 每小时: 检查逾期随访
        self.scheduler.add_job(
            check_overdue_follow_ups,
            trigger=IntervalTrigger(hours=1),
            id="check_overdue_follow_ups",
            name="检查逾期随访",
            replace_existing=True,
        )

        # 每30分钟: 升级未处理预警
        self.scheduler.add_job(
            escalate_unhandled_alerts,
            trigger=IntervalTrigger(minutes=30),
            id="escalate_unhandled_alerts",
            name="升级未处理预警",
            replace_existing=True,
        )

        # 每天8:00: 每日健康巡检
        self.scheduler.add_job(
            generate_daily_summaries,
            trigger=CronTrigger(hour=8, minute=0),
            id="generate_daily_summaries",
            name="每日健康巡检",
            replace_existing=True,
        )

        # 每15分钟: 执行智能推送规则
        self.scheduler.add_job(
            execute_push_rules,
            trigger=IntervalTrigger(minutes=15),
            id="execute_push_rules",
            name="执行智能推送规则",
            replace_existing=True,
        )

        # 每天7:30: 患者自管理（测量提醒 + 宣教 + 服药提醒）
        self.scheduler.add_job(
            patient_self_management,
            trigger=CronTrigger(hour=7, minute=30),
            id="patient_self_management",
            name="患者自管理提醒",
            replace_existing=True,
        )


# 全局单例
scheduler_service = SchedulerService()
