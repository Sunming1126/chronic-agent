from .chat import router as chat_router
from .health import router as health_router
from .user import router as user_router
from .medication import router as medication_router
from .diet import router as diet_router
from .exercise import router as exercise_router
from .report import router as report_router
from .goal import router as goal_router
from .dashboard import router as dashboard_router
from .patient import router as patient_router
from .alert import router as alert_router
from .device import router as device_router
from .follow_up import router as follow_up_router
from .intervention import router as intervention_router
from .education import router as education_router
from .evaluation import router as evaluation_router
from .auth import router as auth_router
from .sys_user import router as sys_user_router
from .sys_role import router as sys_role_router
from .sys_menu import router as sys_menu_router
from .exam import router as exam_router
from .agent_tool import router as agent_tool_router
from .report_interpret import router as report_interpret_router
from .smart_push import router as smart_push_router
from .diet_plan import router as diet_plan_router
from .exercise_prescription import router as exercise_prescription_router
from .mental_health import router as mental_health_router
from .home_stats import router as home_stats_router
from .notification import router as notification_router
from .ai_preference import router as ai_preference_router
from .followup_task import router as followup_task_router
from .followup_workload import router as followup_workload_router
from .followup_workstation import router as followup_workstation_router
from .followup_call import router as followup_call_router
from .followup_trace import router as followup_trace_router
from .followup_stats import router as followup_stats_router
from .key_population import router as key_population_router
from .patient_mgmt import router as patient_mgmt_router
from .voice_call import router as voice_call_router
from .voice_call import audio_router as voice_call_audio_router
from .client_log import router as client_log_router
from .questionnaire import router as questionnaire_router
from .patient_tag import router as patient_tag_router
from .blacklist import router as blacklist_router
from .knowledge import router as knowledge_router
from .batch_message import router as batch_message_router
from .satisfaction import router as satisfaction_router
from .performance import router as performance_router
from .health_map import router as health_map_router
from .monitor_screen import router as monitor_screen_router
from .workstation import router as workstation_router
from .agent_stats import router as agent_stats_router
from .outpatient_patient import router as outpatient_patient_router
from .inpatient_patient import router as inpatient_patient_router
from .tts import router as tts_router
from .stats_report import router as stats_report_router
from .followup_path import router as followup_path_router
from .custom_edu import router as custom_edu_router
from .encounter import router as encounter_router

__all__ = [
    "chat_router",
    "health_router",
    "user_router",
    "medication_router",
    "diet_router",
    "exercise_router",
    "report_router",
    "goal_router",
    "dashboard_router",
    "patient_router",
    "alert_router",
    "device_router",
    "follow_up_router",
    "intervention_router",
    "education_router",
    "evaluation_router",
    "auth_router",
    "sys_user_router",
    "sys_role_router",
    "sys_menu_router",
    "exam_router",
    "agent_tool_router",
    "report_interpret_router",
    "smart_push_router",
    "diet_plan_router",
    "exercise_prescription_router",
    "mental_health_router",
    "home_stats_router",
    "notification_router",
    "ai_preference_router",
    "followup_task_router",
    "followup_workload_router",
    "followup_workstation_router",
    "followup_call_router",
    "followup_trace_router",
    "followup_stats_router",
    "key_population_router",
    "patient_mgmt_router",
    "voice_call_router",
    "voice_call_audio_router",
    "client_log_router",
    "questionnaire_router",
    "patient_tag_router",
    "blacklist_router",
    "knowledge_router",
    "batch_message_router",
    "satisfaction_router",
    "performance_router",
    "health_map_router",
    "monitor_screen_router",
    "workstation_router",
    "agent_stats_router",
    "outpatient_patient_router",
    "inpatient_patient_router",
    "tts_router",
    "stats_report_router",
    "followup_path_router",
    "custom_edu_router",
    "encounter_router",
]
