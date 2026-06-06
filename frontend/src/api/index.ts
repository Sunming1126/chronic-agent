import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

// 请求拦截器 - 自动带上 Authorization header
api.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      router.push('/login')
      ElMessage.error('登录已过期，请重新登录')
    } else {
      ElMessage.error(error.response?.data?.detail || '请求失败')
    }
    return Promise.reject(error)
  }
)

// ========== Chat API ==========
export const chatAPI = {
  sendMessage: (data: { message: string; user_id: number; session_id?: string; role?: string }) => {
    return api.post('/chat', data)
  },
  sendMessageStream: async (
    data: { message: string; user_id: number; session_id?: string; role?: string; voice_mode?: boolean },
    onMessage: (chunk: any) => void,
    onError?: (error: any) => void
  ) => {
    try {
      const token = localStorage.getItem('token')
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (token) headers['Authorization'] = `Bearer ${token}`
      const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers,
        body: JSON.stringify(data),
      })

      if (!response.ok) throw new Error('Stream request failed')

      const reader = response.body?.getReader()
      const decoder = new TextDecoder()

      if (!reader) throw new Error('No reader available')

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n')

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              onMessage(data)
            } catch (e) {
              console.error('Failed to parse SSE data:', e)
            }
          }
        }
      }
    } catch (error) {
      console.error('Stream error:', error)
      if (onError) onError(error)
    }
  },
  getHistory: (userId: number, sessionId?: string) => {
    return api.get(`/chat/history/${userId}`, { params: { session_id: sessionId } })
  },
  clearHistory: (userId: number, sessionId?: string) => {
    return api.delete(`/chat/history/${userId}`, { params: { session_id: sessionId } })
  },
  getSessions: (userId: number) => {
    return api.get(`/chat/sessions/${userId}`)
  }
}

// ========== Health Data API ==========
export const healthAPI = {
  addBloodGlucose: (data: any) => api.post('/health/blood-glucose', data),
  getBloodGlucose: (userId: number, limit = 10) => api.get(`/health/blood-glucose/${userId}`, { params: { limit } }),
  addBloodPressure: (data: any) => api.post('/health/blood-pressure', data),
  getBloodPressure: (userId: number, limit = 10) => api.get(`/health/blood-pressure/${userId}`, { params: { limit } }),
  addWeight: (data: any) => api.post('/health/weight', data),
  getWeight: (userId: number, limit = 10) => api.get(`/health/weight/${userId}`, { params: { limit } }),
}

// ========== User API ==========
export const userAPI = {
  createUser: (data: any) => api.post('/user', data),
  getUser: (userId: number) => api.get(`/user/${userId}`),
  listUsers: () => api.get('/user'),
}

// ========== Medication API ==========
export const medicationAPI = {
  add: (data: any) => api.post('/medication', data),
  list: (userId: number, activeOnly = true) => api.get(`/medication/${userId}`, { params: { active_only: activeOnly } }),
  update: (medicationId: number, data: any) => api.put(`/medication/${medicationId}`, data),
  deactivate: (medicationId: number) => api.delete(`/medication/${medicationId}`),
  addLog: (data: any) => api.post('/medication/log', data),
  getLogs: (userId: number, days = 7) => api.get(`/medication/log/${userId}`, { params: { days } }),
  getAdherence: (userId: number, days = 7) => api.get(`/medication/adherence/${userId}`, { params: { days } }),
}

// ========== Diet API ==========
export const dietAPI = {
  add: (data: any) => api.post('/diet', data),
  list: (userId: number, days = 7) => api.get(`/diet/${userId}`, { params: { days } }),
  analysis: (userId: number, days = 7) => api.get(`/diet/analysis/${userId}`, { params: { days } }),
}

// ========== Exercise API ==========
export const exerciseAPI = {
  add: (data: any) => api.post('/exercise', data),
  list: (userId: number, days = 7) => api.get(`/exercise/${userId}`, { params: { days } }),
  analysis: (userId: number, days = 7) => api.get(`/exercise/analysis/${userId}`, { params: { days } }),
}

// ========== Report API ==========
export const reportAPI = {
  generate: (userId: number, reportType = 'weekly') => api.post(`/report/generate/${userId}`, null, { params: { report_type: reportType } }),
  list: (userId: number) => api.get(`/report/${userId}`),
  detail: (reportId: number) => api.get(`/report/detail/${reportId}`),
}

// ========== Goal API ==========
export const goalAPI = {
  create: (data: any) => api.post('/goal', data),
  list: (userId: number, status?: string) => api.get(`/goal/${userId}`, { params: { status } }),
  update: (goalId: number, data: any) => api.put(`/goal/${goalId}`, data),
  progress: (userId: number) => api.get(`/goal/progress/${userId}`),
}

// ========== Dashboard API ==========
export const dashboardAPI = {
  get: (userId: number) => api.get(`/dashboard/${userId}`),
  riskAssessment: (userId: number) => api.get(`/risk-assessment/${userId}`),
}

// ========== Patient Profile API ==========
export const patientAPI = {
  // 旧版兼容
  createProfile: (data: any) => api.post('/patient/profile', data),
  getProfile: (userId: number) => api.get(`/patient/profile/${userId}`),
  riskFactors: (userId: number) => api.get(`/patient/risk-factors/${userId}`),
  // 分步保存
  saveStep: (userId: number, stepNo: number, data: any) =>
    api.put(`/patient/profile/${userId}/step/${stepNo}`, { data }),
  getProgress: (userId: number) => api.get(`/patient/profile/${userId}/progress`),
  // 生活方式
  saveLifestyle: (profileId: number, data: any) => api.post(`/patient/lifestyle/${profileId}`, data),
  getLifestyle: (profileId: number) => api.get(`/patient/lifestyle/${profileId}`),
  deleteLifestyle: (profileId: number) => api.delete(`/patient/lifestyle/${profileId}`),
  // 既往病史
  addMedicalHistory: (profileId: number, data: any) =>
    api.post(`/patient/medical-history?profile_id=${profileId}`, data),
  listMedicalHistory: (profileId: number) =>
    api.get(`/patient/medical-history?profile_id=${profileId}`),
  deleteMedicalHistory: (itemId: number) => api.delete(`/patient/medical-history/${itemId}`),
  // 家族史
  addFamilyHistory: (profileId: number, data: any) =>
    api.post(`/patient/family-history?profile_id=${profileId}`, data),
  listFamilyHistory: (profileId: number) =>
    api.get(`/patient/family-history?profile_id=${profileId}`),
  deleteFamilyHistory: (itemId: number) => api.delete(`/patient/family-history/${itemId}`),
  // 过敏记录
  addAllergy: (profileId: number, data: any) =>
    api.post(`/patient/allergy?profile_id=${profileId}`, data),
  listAllergy: (profileId: number) => api.get(`/patient/allergy?profile_id=${profileId}`),
  deleteAllergy: (itemId: number) => api.delete(`/patient/allergy/${itemId}`),
  // 辅助检查基线
  saveLabBaseline: (profileId: number, data: any) =>
    api.post(`/patient/lab-baseline/${profileId}`, data),
  getLabBaseline: (profileId: number) => api.get(`/patient/lab-baseline/${profileId}`),
  // 增强版风险评估
  riskAssessment: (userId: number) => api.get(`/patient/risk-assessment/${userId}`),
  // 身份证查档
  lookupByIdCard: (idCardNo: string) => api.get(`/patient/lookup`, { params: { id_card_no: idCardNo } }),
}

// ========== Alert API ==========
export const alertAPI = {
  list: (userId: number, params?: any) => api.get(`/alert/${userId}`, { params }),
  unreadCount: (userId: number) => api.get(`/alert/unread-count/${userId}`),
  markRead: (alertId: number) => api.put(`/alert/${alertId}/read`),
  batchRead: (userId: number) => api.put(`/alert/batch-read/${userId}`),
  handle: (alertId: number, data: any) => api.put(`/alert/${alertId}/handle`, data),
  getRules: (userId: number) => api.get(`/alert/rules/${userId}`),
  createRule: (data: any) => api.post('/alert/rules', data),
}

// ========== Device API ==========
export const deviceAPI = {
  bind: (data: any) => api.post('/device/bind', data),
  list: (userId: number) => api.get(`/device/${userId}`),
  unbind: (deviceId: number) => api.delete(`/device/${deviceId}`),
  uploadData: (data: any) => api.post('/device/data', data),
}

// ========== Follow-up API ==========
export const followUpAPI = {
  getTemplates: () => api.get('/follow-up/templates'),
  createPlan: (data: any) => api.post('/follow-up/plan', data),
  getPlans: (userId: number, status?: string) => api.get(`/follow-up/plan/${userId}`, { params: { status } }),
  createRecord: (data: any) => api.post('/follow-up/record', data),
  getRecords: (userId: number, planId?: number) => api.get(`/follow-up/record/${userId}`, { params: { plan_id: planId } }),
  aiSuggest: (data: { user_id: number; record_id?: number; disease_type?: string }) =>
    api.post('/follow-up/ai-suggest', data),
}

// ========== Intervention API ==========
export const interventionAPI = {
  createPlan: (data: any) => api.post('/intervention/plan', data),
  getPlans: (userId: number, role?: string) => api.get(`/intervention/plan/${userId}`, { params: { role } }),
  updatePlan: (planId: number, data: any) => api.put(`/intervention/plan/${planId}`, data),
  aiGenerate: (data: { user_id: number; plan_type: string; role: string }) =>
    api.post('/intervention/ai-generate', data, { timeout: 60000 }),
}

// ========== Education API ==========
export const educationAPI = {
  push: (data: any) => api.post('/education/push', data),
  list: (userId: number, params?: any) => api.get(`/education/${userId}`, { params }),
  markRead: (educationId: number) => api.put(`/education/${educationId}/read`),
}

// ========== Evaluation API ==========
export const evaluationAPI = {
  generateControlRate: (userId: number, periodType = 'monthly') => api.post(`/evaluation/control-rate/${userId}`, null, { params: { period_type: periodType } }),
  getControlRates: (userId: number) => api.get(`/evaluation/control-rate/${userId}`),
  addComplication: (data: any) => api.post('/evaluation/complication', data),
  getComplications: (userId: number) => api.get(`/evaluation/complication/${userId}`),
  getKPI: () => api.get('/evaluation/kpi'),
  getPopulationStats: () => api.get('/evaluation/population'),
  getRanking: (limit?: number) => api.get('/evaluation/ranking', { params: { limit } }),
  getTrend: (userId: number, limit?: number) => api.get(`/evaluation/trend/${userId}`, { params: { limit } }),
}

// ========== Exam API ==========
export const examAPI = {
  list: (params?: any) => api.get('/exam/list', { params }),
  detail: (reportId: number) => api.get(`/exam/${reportId}`),
  byUser: (userId: number) => api.get(`/exam/user/${userId}`),
}

// ========== Auth API ==========
export const authAPI = {
  login: (data: { username: string; password: string }) => api.post('/auth/login', data),
  getInfo: () => api.get('/auth/info'),
}

// ========== 系统用户 API ==========
export const sysUserAPI = {
  list: (keyword?: string) => api.get('/sys-user', { params: { keyword } }),
  create: (data: any) => api.post('/sys-user', data),
  update: (id: number, data: any) => api.put(`/sys-user/${id}`, data),
  delete: (id: number) => api.delete(`/sys-user/${id}`),
}

// ========== 系统角色 API ==========
export const sysRoleAPI = {
  list: () => api.get('/sys-role'),
  create: (data: any) => api.post('/sys-role', data),
  update: (id: number, data: any) => api.put(`/sys-role/${id}`, data),
  delete: (id: number) => api.delete(`/sys-role/${id}`),
}

// ========== 系统菜单 API ==========
export const sysMenuAPI = {
  tree: () => api.get('/sys-menu/tree'),
  list: () => api.get('/sys-menu'),
  create: (data: any) => api.post('/sys-menu', data),
  update: (id: number, data: any) => api.put(`/sys-menu/${id}`, data),
  delete: (id: number) => api.delete(`/sys-menu/${id}`),
}

// ========== Agent工具管理 API ==========
export const agentToolAPI = {
  // 工具组
  getGroups: () => api.get('/agent-tool/groups'),
  createGroup: (data: any) => api.post('/agent-tool/groups', data),
  updateGroup: (id: number, data: any) => api.put(`/agent-tool/groups/${id}`, data),
  deleteGroup: (id: number) => api.delete(`/agent-tool/groups/${id}`),
  // 工具
  getTools: (groupId?: number) => api.get('/agent-tool/tools', { params: { group_id: groupId } }),
  updateTool: (id: number, data: any) => api.put(`/agent-tool/tools/${id}`, data),
  toggleToolStatus: (id: number, status: number) => api.put(`/agent-tool/tools/${id}/status`, { status }),
  // 同步
  syncTools: () => api.post('/agent-tool/sync'),
}

// ========== Agent技能管理 API ==========
export const agentSkillAPI = {
  getSkills: () => api.get('/agent-tool/skills'),
  createSkill: (data: any) => api.post('/agent-tool/skills', data),
  getSkill: (id: number) => api.get(`/agent-tool/skills/${id}`),
  updateSkill: (id: number, data: any) => api.put(`/agent-tool/skills/${id}`, data),
  deleteSkill: (id: number) => api.delete(`/agent-tool/skills/${id}`),
  getSkillTools: (id: number) => api.get(`/agent-tool/skills/${id}/tools`),
  updateSkillTools: (id: number, toolIds: number[]) => api.put(`/agent-tool/skills/${id}/tools`, { tool_ids: toolIds }),
}

// ========== 报告AI解读 API ==========
export const reportInterpretAPI = {
  history: (userId?: number) => api.get('/report-interpret/history', { params: { user_id: userId } }),
  detail: (id: number) => api.get(`/report-interpret/detail/${id}`),
  interpret: (formData: FormData) => api.post('/report-interpret/interpret', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000,
  }),
}

// ========== 智能推送 API ==========
export const smartPushAPI = {
  summary: () => api.get('/smart-push/summary'),
  records: (params?: any) => api.get('/smart-push/records', { params }),
  createRecord: (data: any) => api.post('/smart-push/records', data),
  retryRecord: (id: number) => api.put(`/smart-push/records/${id}/retry`),
  templates: () => api.get('/smart-push/templates'),
  createTemplate: (data: any) => api.post('/smart-push/templates', data),
  deleteTemplate: (id: number) => api.delete(`/smart-push/templates/${id}`),
  rules: () => api.get('/smart-push/rules'),
  createRule: (data: any) => api.post('/smart-push/rules', data),
  toggleRule: (id: number) => api.put(`/smart-push/rules/${id}/toggle`),
  deleteRule: (id: number) => api.delete(`/smart-push/rules/${id}`),
}

// ========== 饮食方案 API ==========
export const dietPlanAPI = {
  summary: () => api.get('/diet-plan/summary'),
  list: (params?: any) => api.get('/diet-plan/list', { params }),
  create: (data: any) => api.post('/diet-plan', data),
  update: (id: number, data: any) => api.put(`/diet-plan/${id}`, data),
}

// ========== 运动处方 API ==========
export const exercisePrescriptionAPI = {
  summary: () => api.get('/exercise-prescription/summary'),
  list: (params?: any) => api.get('/exercise-prescription/list', { params }),
  create: (data: any) => api.post('/exercise-prescription', data),
  update: (id: number, data: any) => api.put(`/exercise-prescription/${id}`, data),
}

// ========== 心理健康 API ==========
export const mentalHealthAPI = {
  assessments: (userId?: number) => api.get('/mental-health/assessments', { params: { user_id: userId } }),
  createAssessment: (data: any) => api.post('/mental-health/assessments', data),
  articles: (category?: string) => api.get('/mental-health/articles', { params: { category } }),
  createArticle: (data: any) => api.post('/mental-health/articles', data),
  markArticleRead: (id: number) => api.put(`/mental-health/articles/${id}/read`),
  interventions: (userId?: number) => api.get('/mental-health/interventions', { params: { user_id: userId } }),
  createIntervention: (data: any) => api.post('/mental-health/interventions', data),
}

// ========== 首页统计 API ==========
export const homeStatsAPI = {
  getStats: () => api.get('/home/stats'),
}

// ========== AI 偏好设置 API ==========
export const aiPreferenceAPI = {
  get: (userId: number) => api.get(`/ai-preference/${userId}`),
  update: (userId: number, data: any) => api.put(`/ai-preference/${userId}`, data),
  completeGuide: (userId: number) => api.post(`/ai-preference/${userId}/complete-guide`),
}

// ========== 通知 API ==========
export const notificationAPI = {
  list: (userId: number, params?: any) => api.get(`/notification/${userId}`, { params }),
  unreadCount: (userId: number) => api.get(`/notification/${userId}/unread-count`),
  markRead: (notificationId: number) => api.put(`/notification/${notificationId}/read`),
  batchRead: (userId: number) => api.put(`/notification/batch-read/${userId}`),
  dismiss: (notificationId: number) => api.put(`/notification/${notificationId}/dismiss`),
}

// ========== 随访任务配置 API ==========
export const followUpTaskAPI = {
  stats: () => api.get('/followup-task/stats'),
  list: (params?: any) => api.get('/followup-task/list', { params }),
  create: (data: any) => api.post('/followup-task', data),
  update: (id: number, data: any) => api.put(`/followup-task/${id}`, data),
  toggle: (id: number) => api.put(`/followup-task/${id}/toggle`),
}

// ========== 工作量看板 API ==========
export const followUpWorkloadAPI = {
  stats: () => api.get('/followup-workload/stats'),
  staff: () => api.get('/followup-workload/staff'),
  chart: (days?: number) => api.get('/followup-workload/chart', { params: { days } }),
}

// ========== 随访工作站 API ==========
export const followUpWorkstationAPI = {
  tasks: (params?: any) => api.get('/followup-workstation/tasks', { params }),
  complete: (data: any) => api.post('/followup-workstation/complete', data),
  patientContext: (id: number) => api.get(`/followup-workstation/patient-context/${id}`),
  submit: (data: any) => api.post('/followup-workstation/submit', data),
}

// ========== 云呼叫 API ==========
export const followUpCallAPI = {
  stats: () => api.get('/followup-call/stats'),
  history: (params?: any) => api.get('/followup-call/history', { params }),
  create: (data: any) => api.post('/followup-call/create', data),
  lookup: (phone: string) => api.get('/followup-call/lookup', { params: { phone } }),
}

// ========== 随访追踪 API ==========
export const followUpTraceAPI = {
  search: (keyword: string) => api.get('/followup-trace/search', { params: { keyword } }),
  patient: (id: number) => api.get(`/followup-trace/patient/${id}`),
  timeline: (id: number, limit?: number) => api.get(`/followup-trace/timeline/${id}`, { params: { limit } }),
}

// ========== 随访统计 API ==========
export const followUpStatsAPI = {
  summary: (params?: any) => api.get('/followup-stats/summary', { params }),
  trend: (months?: number) => api.get('/followup-stats/trend', { params: { months } }),
  distribution: () => api.get('/followup-stats/distribution'),
  ranking: (limit?: number) => api.get('/followup-stats/ranking', { params: { limit } }),
}

// ========== 重点人群 API ==========
export const keyPopulationAPI = {
  categories: () => api.get('/key-population/categories'),
  list: (params?: any) => api.get('/key-population/list', { params }),
  update: (id: number, data: any) => api.put(`/key-population/${id}`, data),
  createFollowup: (id: number, data: any) => api.post(`/key-population/${id}/followup`, data),
}

// ========== 患者管理 API ==========
export const patientMgmtAPI = {
  list: (params?: any) => api.get('/patient-mgmt/list', { params }),
  summary: (userId: number) => api.get(`/patient-mgmt/${userId}/summary`),
}

// ========== 语音外呼随访 API ==========
export const voiceCallAPI = {
  getToken: (operatorEmail: string) =>
    api.post('/voice-call/token', { operator_email: operatorEmail }),
  callFinished: (data: {
    tccc_session_id: string; patient_id: number;
    plan_id?: number; duration: number; operator_name?: string; phone?: string
  }) => api.post('/voice-call/finish', data),
  getStatus: (sessionId: number) =>
    api.get(`/voice-call/status/${sessionId}`),
  extractData: (data: { session_id: number; transcript?: string }) =>
    api.post('/voice-call/extract', data),
  uploadAudio: (formData: FormData) =>
    api.post('/voice-call/upload-audio', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  uploadRecording: (formData: FormData) =>
    api.post('/voice-call/upload-recording', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  getAudioUrl: (sessionId: number) =>
    `/api/voice-call/audio/${sessionId}`,
  extractIncremental: (data: { transcript: string; previous_data?: any }) =>
    api.post('/voice-call/extract-incremental', data),
}

// ========== 问卷管理 API ==========
export const questionnaireAPI = {
  list: (params?: any) => api.get('/questionnaire', { params }),
  create: (data: any) => api.post('/questionnaire', data),
  detail: (id: number) => api.get(`/questionnaire/${id}`),
  update: (id: number, data: any) => api.put(`/questionnaire/${id}`, data),
  delete: (id: number) => api.delete(`/questionnaire/${id}`),
  updateQuestions: (id: number, data: any) => api.post(`/questionnaire/${id}/questions`, data),
  publish: (id: number) => api.post(`/questionnaire/${id}/publish`),
  distribute: (id: number, data: any) => api.post(`/questionnaire/${id}/distribute`, data),
  submitResponse: (data: any) => api.post('/questionnaire/response', data),
  getResponse: (responseId: number) => api.get(`/questionnaire/response/${responseId}`),
  listResponses: (id: number, params?: any) => api.get(`/questionnaire/${id}/responses`, { params }),
  analytics: (id: number) => api.get(`/questionnaire/analytics/${id}`),
}

// ========== 患者标签 API ==========
export const patientTagAPI = {
  listTypes: () => api.get('/patient-tag/types'),
  createType: (data: any) => api.post('/patient-tag/types', data),
  updateType: (id: number, data: any) => api.put(`/patient-tag/types/${id}`, data),
  deleteType: (id: number) => api.delete(`/patient-tag/types/${id}`),
  listTags: (params?: any) => api.get('/patient-tag/tags', { params }),
  createTag: (data: any) => api.post('/patient-tag/tags', data),
  updateTag: (id: number, data: any) => api.put(`/patient-tag/tags/${id}`, data),
  deleteTag: (id: number) => api.delete(`/patient-tag/tags/${id}`),
  bindTags: (data: any) => api.post('/patient-tag/bindtags', data),
  unbindTags: (data: any) => api.delete('/patient-tag/unbind', { data }),
  filterPatients: (params?: any) => api.get('/patient-tag/patients', { params }),
}

// ========== 黑名单管理 API ==========
export const blacklistAPI = {
  list: (params?: any) => api.get('/blacklist', { params }),
  create: (data: any) => api.post('/blacklist', data),
  update: (id: number, data: any) => api.put(`/blacklist/${id}`, data),
  delete: (id: number) => api.delete(`/blacklist/${id}`),
  batchImport: (data: any) => api.post('/blacklist/batch-import', data),
  check: (patientId: number) => api.get(`/blacklist/check/${patientId}`),
  stats: () => api.get('/blacklist/stats'),
}

// ========== 知识库 API ==========
export const knowledgeAPI = {
  listCategories: () => api.get('/knowledge/categories'),
  createCategory: (data: any) => api.post('/knowledge/categories', data),
  updateCategory: (id: number, data: any) => api.put(`/knowledge/categories/${id}`, data),
  deleteCategory: (id: number) => api.delete(`/knowledge/categories/${id}`),
  listArticles: (params?: any) => api.get('/knowledge/articles', { params }),
  createArticle: (data: any) => api.post('/knowledge/articles', data),
  getArticle: (id: number) => api.get(`/knowledge/articles/${id}`),
  updateArticle: (id: number, data: any) => api.put(`/knowledge/articles/${id}`, data),
  deleteArticle: (id: number) => api.delete(`/knowledge/articles/${id}`),
  publishArticle: (id: number) => api.post(`/knowledge/articles/${id}/publish`),
  search: (params?: any) => api.get('/knowledge/search', { params }),
  recommend: (params?: any) => api.get('/knowledge/recommend', { params }),
  batchImport: (data: any) => api.post('/knowledge/batch-import', data),
}

// ========== 自定义宣教 API ==========
export const customEduAPI = {
  list: (params?: any) => api.get('/custom-edu/materials', { params }),
  get: (id: number) => api.get(`/custom-edu/materials/${id}`),
  create: (data: any) => api.post('/custom-edu/materials', data),
  update: (id: number, data: any) => api.put(`/custom-edu/materials/${id}`, data),
  approve: (id: number) => api.post(`/custom-edu/materials/${id}/approve`),
  reject: (id: number, reason?: string) => api.post(`/custom-edu/materials/${id}/reject`, null, { params: { reason } }),
  delete: (id: number) => api.delete(`/custom-edu/materials/${id}`),
  stats: () => api.get('/custom-edu/stats'),
}

// ========== 批量消息 API ==========
export const batchMessageAPI = {
  listTemplates: (params?: any) => api.get('/batch-message/templates', { params }),
  createTemplate: (data: any) => api.post('/batch-message/templates', data),
  updateTemplate: (id: number, data: any) => api.put(`/batch-message/templates/${id}`, data),
  deleteTemplate: (id: number) => api.delete(`/batch-message/templates/${id}`),
  listJobs: (params?: any) => api.get('/batch-message/jobs', { params }),
  createJob: (data: any) => api.post('/batch-message/jobs', data),
  getJob: (id: number) => api.get(`/batch-message/jobs/${id}`),
  sendJob: (id: number) => api.post(`/batch-message/jobs/${id}/send`),
  cancelJob: (id: number) => api.post(`/batch-message/jobs/${id}/cancel`),
  listRecords: (id: number, params?: any) => api.get(`/batch-message/jobs/${id}/records`, { params }),
  retryFailed: (id: number) => api.post(`/batch-message/jobs/${id}/retry-failed`),
  stats: () => api.get('/batch-message/stats'),
}

// ========== 满意度调查 API ==========
export const satisfactionAPI = {
  list: (params?: any) => api.get('/satisfaction/surveys', { params }),
  create: (data: any) => api.post('/satisfaction/surveys', data),
  detail: (id: number) => api.get(`/satisfaction/surveys/${id}`),
  update: (id: number, data: any) => api.put(`/satisfaction/surveys/${id}`, data),
  activate: (id: number) => api.post(`/satisfaction/surveys/${id}/activate`),
  distribute: (id: number) => api.post(`/satisfaction/surveys/${id}/distribute`),
  analytics: () => api.get('/satisfaction/analytics'),
}

// ========== 绩效统计 API ==========
export const performanceAPI = {
  summary: (params?: any) => api.get('/performance/summary', { params }),
  staff: (staffId: number, params?: any) => api.get(`/performance/staff/${staffId}`, { params }),
  ranking: (params?: any) => api.get('/performance/ranking', { params }),
  department: (params?: any) => api.get('/performance/department', { params }),
  trend: (params?: any) => api.get('/performance/trend', { params }),
  calculate: (data: any) => api.post('/performance/calculate', data),
}

// ========== 健康地图 API ==========
export const healthMapAPI = {
  distribution: (params?: any) => api.get('/health-map/distribution', { params }),
  heatmap: (params?: any) => api.get('/health-map/heatmap', { params }),
  clusters: (params?: any) => api.get('/health-map/clusters', { params }),
  areaStats: (area: string) => api.get(`/health-map/area-stats/${area}`),
}

// ========== 数据监控大屏 API ==========
export const monitorAPI = {
  overview: () => api.get('/monitor/overview'),
  realtime: () => api.get('/monitor/realtime'),
  diseaseDistribution: () => api.get('/monitor/disease-distribution'),
  managementStatus: () => api.get('/monitor/management-status'),
  trend: (params?: any) => api.get('/monitor/trend', { params }),
}

// ========== 统计报表 API ==========
export const statsReportAPI = {
  patient: (params?: any) => api.get('/stats-report/patient', { params }),
  followup: (params?: any) => api.get('/stats-report/followup', { params }),
  alert: (params?: any) => api.get('/stats-report/alert', { params }),
  control: (params?: any) => api.get('/stats-report/control', { params }),
}

// ========== 随访路径 API ==========
export const followupPathAPI = {
  list: (params?: any) => api.get('/followup-paths', { params }),
  get: (id: number) => api.get(`/followup-paths/${id}`),
  create: (data: any) => api.post('/followup-paths', data),
  update: (id: number, data: any) => api.put(`/followup-paths/${id}`, data),
  delete: (id: number) => api.delete(`/followup-paths/${id}`),
}

// ========== 门诊患者 API ==========
export const outpatientPatientAPI = {
  list: (params?: any) => api.get('/outpatient-patient/list', { params }),
  stats: () => api.get('/outpatient-patient/stats'),
  import: (formData: FormData) => api.post('/outpatient-patient/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  templateUrl: '/api/outpatient-patient/template',
}

// ========== 住院患者 API ==========
export const inpatientPatientAPI = {
  list: (params?: any) => api.get('/inpatient-patient/list', { params }),
  stats: () => api.get('/inpatient-patient/stats'),
  import: (formData: FormData) => api.post('/inpatient-patient/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  templateUrl: '/api/inpatient-patient/template',
}

// ========== 就诊记录 API ==========
export const encounterAPI = {
  list: (params?: any) => api.get('/encounter/list', { params }),
  detail: (id: number) => api.get(`/encounter/detail/${id}`),
  create: (data: any) => api.post('/encounter/create', data),
  update: (id: number, data: any) => api.put(`/encounter/update/${id}`, data),
  delete: (id: number) => api.delete(`/encounter/delete/${id}`),
  patientHistory: (userId: number, params?: any) => api.get(`/encounter/patient-history/${userId}`, { params }),
  stats: (params?: any) => api.get('/encounter/stats', { params }),
}

// ========== 健康管理工作台 API ==========
export const workstationAPI = {
  get: (userId: number) => api.get(`/workstation/${userId}`),
}

// ========== TTS 语音合成 API ==========
export const ttsAPI = {
  /** 合成语音，返回 MP3 音频流 (Response 对象) */
  synthesize: async (text: string, voice?: string): Promise<Response> => {
    const token = localStorage.getItem('token')
    const headers: Record<string, string> = { 'Content-Type': 'application/json' }
    if (token) headers['Authorization'] = `Bearer ${token}`
    const resp = await fetch('/api/tts/synthesize', {
      method: 'POST',
      headers,
      body: JSON.stringify({ text, voice }),
    })
    if (!resp.ok) throw new Error('TTS 合成失败')
    return resp
  },
  /** 获取可用语音列表 */
  voices: () => api.get('/tts/voices'),
}

export default api
