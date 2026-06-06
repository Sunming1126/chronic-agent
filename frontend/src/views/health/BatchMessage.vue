<template>
  <div class="batch-message-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Message /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.totalJobs }}</div>
            <div class="summary-label">任务总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><Loading /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.sending }}</div>
            <div class="summary-label">发送中</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><CircleCheck /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.completed }}</div>
            <div class="summary-label">已完成</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f89898);">
            <el-icon :size="28" color="#fff"><CircleClose /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.failed }}</div>
            <div class="summary-label">失败</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Tabs -->
    <el-card shadow="never">
      <el-tabs v-model="activeTab">
        <!-- Tab 1: Batch Jobs -->
        <el-tab-pane label="批量任务" name="jobs">
          <div class="tab-toolbar">
            <el-input v-model="jobSearch" placeholder="搜索任务名称" clearable :prefix-icon="Search" style="width: 220px;" @keyup.enter="loadJobs" @clear="loadJobs" />
            <el-select v-model="jobStatusFilter" placeholder="任务状态" clearable style="width: 130px; margin-left: 12px;" @change="loadJobs">
              <el-option label="待发送" value="pending" />
              <el-option label="发送中" value="sending" />
              <el-option label="已完成" value="completed" />
              <el-option label="失败" value="failed" />
              <el-option label="已取消" value="cancelled" />
            </el-select>
            <el-date-picker v-model="jobDateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" style="margin-left: 12px;" value-format="YYYY-MM-DD" @change="loadJobs" />
            <div style="flex: 1;" />
            <el-button type="primary" :icon="Plus" @click="handleCreateJob">创建任务</el-button>
          </div>

          <el-table :data="jobList" stripe v-loading="jobsLoading" style="width: 100%; margin-top: 16px;">
            <el-table-column prop="name" label="任务名称" min-width="180" show-overflow-tooltip />
            <el-table-column label="渠道" width="90" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="channelTagType(row.channel)">{{ channelLabel(row.channel) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="模板" width="140" show-overflow-tooltip>
              <template #default="{ row }">{{ row.template_name || '-' }}</template>
            </el-table-column>
            <el-table-column label="目标人数" width="90" align="center">
              <template #default="{ row }">{{ row.target_count || 0 }}</template>
            </el-table-column>
            <el-table-column label="进度" width="160">
              <template #default="{ row }">
                <el-progress :percentage="row.target_count ? Math.round((row.sent_count || 0) / row.target_count * 100) : 0" :status="row.status === 'failed' ? 'exception' : row.status === 'completed' ? 'success' : undefined" :stroke-width="14" text-inside />
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="jobStatusTagType(row.status)" effect="dark">{{ jobStatusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="170" />
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="handleJobDetail(row)">详情</el-button>
                <el-button v-if="row.status === 'pending'" type="success" link size="small" @click="handleSendJob(row)">发送</el-button>
                <el-button v-if="row.status === 'sending'" type="warning" link size="small" @click="handleCancelJob(row)">取消</el-button>
                <el-button v-if="['pending', 'failed', 'cancelled'].includes(row.status)" type="danger" link size="small" @click="handleDeleteJob(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-wrapper">
            <el-pagination background layout="total, sizes, prev, pager, next" :total="jobTotal" v-model:current-page="jobPage" v-model:page-size="jobPageSize" :page-sizes="[20, 50, 100]" @size-change="loadJobs" @current-change="loadJobs" />
          </div>
        </el-tab-pane>

        <!-- Tab 2: Template Management -->
        <el-tab-pane label="模板管理" name="templates">
          <div class="tab-toolbar">
            <el-input v-model="tplSearch" placeholder="搜索模板名称" clearable :prefix-icon="Search" style="width: 220px;" @keyup.enter="loadTemplates" @clear="loadTemplates" />
            <el-select v-model="tplChannelFilter" placeholder="渠道筛选" clearable style="width: 130px; margin-left: 12px;" @change="loadTemplates">
              <el-option label="短信" value="sms" />
              <el-option label="微信" value="wechat" />
              <el-option label="APP推送" value="app" />
              <el-option label="站内信" value="internal" />
            </el-select>
            <div style="flex: 1;" />
            <el-button type="primary" :icon="Plus" @click="handleCreateTemplate">新建模板</el-button>
          </div>

          <el-row :gutter="16" v-loading="templatesLoading" style="margin-top: 16px;">
            <el-col :span="6" v-for="tpl in templateList" :key="tpl.id" style="margin-bottom: 16px;">
              <el-card shadow="hover" class="template-card" :body-style="{ padding: '16px' }">
                <div class="tpl-header">
                  <div class="tpl-channel-icon" :style="{ background: channelGradient(tpl.channel) }">
                    <el-icon :size="20" color="#fff"><component :is="channelIcon(tpl.channel)" /></el-icon>
                  </div>
                  <div class="tpl-info">
                    <div class="tpl-name">{{ tpl.name }}</div>
                    <el-tag size="small" type="info">{{ channelLabel(tpl.channel) }}</el-tag>
                  </div>
                </div>
                <div class="tpl-content" v-html="highlightVariables(tpl.content || '')"></div>
                <div class="tpl-footer">
                  <span class="tpl-date">{{ tpl.updated_at?.slice(0, 10) || tpl.created_at?.slice(0, 10) }}</span>
                  <span class="tpl-usage">使用 {{ tpl.usage_count || 0 }} 次</span>
                </div>
                <div class="tpl-actions">
                  <el-button type="primary" link size="small" @click="handleEditTemplate(tpl)">编辑</el-button>
                  <el-button type="success" link size="small" @click="handleCopyTemplate(tpl)">复制</el-button>
                  <el-button type="danger" link size="small" @click="handleDeleteTemplate(tpl)">删除</el-button>
                </div>
              </el-card>
            </el-col>
            <el-col :span="24" v-if="templateList.length === 0 && !templatesLoading">
              <el-empty description="暂无模板" />
            </el-col>
          </el-row>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- Create Job Dialog -->
    <el-drawer v-model="showJobDialog" title="创建批量任务" size="80%" destroy-on-close direction="rtl">
      <el-form :model="jobForm" label-width="100px" :rules="jobRules" ref="jobFormRef">
        <el-row :gutter="24">
          <el-col :span="12">
            <el-form-item label="任务名称" prop="name">
              <el-input v-model="jobForm.name" placeholder="请输入任务名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="发送渠道" prop="channel">
              <el-select v-model="jobForm.channel" style="width: 100%;" @change="handleJobChannelChange">
                <el-option label="短信" value="sms" />
                <el-option label="微信" value="wechat" />
                <el-option label="APP推送" value="app" />
                <el-option label="站内信" value="internal" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="消息模板" prop="template_id">
              <el-select v-model="jobForm.template_id" style="width: 100%;" placeholder="选择模板" filterable>
                <el-option v-for="t in channelTemplates" :key="t.id" :label="t.name" :value="t.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="定时发送">
              <el-date-picker v-model="jobForm.scheduled_at" type="datetime" placeholder="留空则立即发送" style="width: 100%;" value-format="YYYY-MM-DD HH:mm:ss" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="目标患者" prop="target_type">
              <el-radio-group v-model="jobForm.target_type">
                <el-radio value="all">全部患者</el-radio>
                <el-radio value="disease">按病种</el-radio>
                <el-radio value="tag">按标签</el-radio>
                <el-radio value="custom">自定义列表</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="jobForm.target_type === 'disease'">
            <el-form-item label="选择病种">
              <el-select v-model="jobForm.target_disease" multiple style="width: 100%;">
                <el-option label="糖尿病" value="diabetes" />
                <el-option label="高血压" value="hypertension" />
                <el-option label="合并" value="both" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="jobForm.target_type === 'tag'">
            <el-form-item label="选择标签">
              <el-select v-model="jobForm.target_tags" multiple style="width: 100%;" filterable>
                <el-option v-for="tag in availableTags" :key="tag.id" :label="tag.name" :value="tag.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24" v-if="jobForm.target_type === 'custom'">
            <el-form-item label="患者ID">
              <el-input v-model="jobForm.target_ids_text" type="textarea" :rows="4" placeholder="每行一个患者ID" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="变量替换">
              <div class="variable-hint">模板中的 <code>{'{{姓名}}'}</code>、<code>{'{{病种}}'}</code> 等变量将自动替换为患者实际信息</div>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="showJobDialog = false">取消</el-button>
        <el-button type="primary" @click="submitJobForm" :loading="jobSubmitting">创建任务</el-button>
      </template>
    </el-drawer>

    <!-- Send Confirmation Dialog -->
    <el-dialog v-model="showSendConfirm" title="确认发送" width="500px">
      <div class="send-confirm-content">
        <el-icon :size="48" color="#E6A23C" style="margin-bottom: 16px;"><Warning /></el-icon>
        <h3>确认发送批量消息？</h3>
        <p>任务名称：<strong>{{ sendConfirmJob?.name }}</strong></p>
        <p>目标人数：<strong>{{ sendConfirmJob?.target_count }}</strong> 人</p>
        <p>发送渠道：<strong>{{ channelLabel(sendConfirmJob?.channel) }}</strong></p>
        <el-alert type="warning" :closable="false" style="margin-top: 12px;">发送后将无法撤回，请确认信息无误</el-alert>
      </div>
      <template #footer>
        <el-button @click="showSendConfirm = false">取消</el-button>
        <el-button type="primary" @click="confirmSend" :loading="sendSubmitting">确认发送</el-button>
      </template>
    </el-dialog>

    <!-- Template Dialog -->
    <el-drawer v-model="showTplDialog" :title="tplForm.id ? '编辑模板' : '新建模板'" size="700px" destroy-on-close direction="rtl">
      <el-form :model="tplForm" label-width="90px" :rules="tplRules" ref="tplFormRef">
        <el-form-item label="模板名称" prop="name">
          <el-input v-model="tplForm.name" placeholder="请输入模板名称" />
        </el-form-item>
        <el-form-item label="消息渠道" prop="channel">
          <el-select v-model="tplForm.channel" style="width: 100%;">
            <el-option label="短信" value="sms" />
            <el-option label="微信" value="wechat" />
            <el-option label="APP推送" value="app" />
            <el-option label="站内信" value="internal" />
          </el-select>
        </el-form-item>
        <el-form-item label="模板内容" prop="content">
          <el-input v-model="tplForm.content" type="textarea" :rows="8" placeholder="输入模板内容，支持 {{变量}} 格式" />
          <div class="tpl-preview-label">预览效果：</div>
          <div class="tpl-preview" v-html="highlightVariables(tplForm.content || '')"></div>
        </el-form-item>
        <el-form-item label="常用变量">
          <div class="variable-chips">
            <el-tag v-for="v in commonVariables" :key="v" class="var-chip" @click="insertVariable(v)" effect="plain" style="cursor: pointer;">{{ `\{\{${v}\}\}` }}</el-tag>
          </div>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="tplForm.remark" placeholder="模板用途说明" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showTplDialog = false">取消</el-button>
        <el-button type="primary" @click="submitTplForm" :loading="tplSubmitting">确定</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Message, Loading, CircleCheck, CircleClose, Plus, Search, Warning, ChatDotRound, Iphone, Bell, Promotion } from '@element-plus/icons-vue'
import axios from 'axios'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const http = axios.create({ baseURL: '', timeout: 30000 })
http.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ---- State ----
const stats = reactive({ totalJobs: 0, sending: 0, completed: 0, failed: 0 })
const activeTab = ref('jobs')

// Jobs
const jobList = ref<any[]>([])
const jobsLoading = ref(false)
const jobSearch = ref('')
const jobStatusFilter = ref('')
const jobDateRange = ref<string[]>([])
const jobPage = ref(1)
const jobPageSize = ref(20)
const jobTotal = ref(0)

// Templates
const templateList = ref<any[]>([])
const templatesLoading = ref(false)
const tplSearch = ref('')
const tplChannelFilter = ref('')
const commonVariables = ['姓名', '病种', '年龄', '手机号', '管理医生', '下次随访日期', '最近血糖', '最近血压']

// Job dialog
const showJobDialog = ref(false)
const jobForm = reactive({
  name: '', channel: 'sms', template_id: null as number | null, scheduled_at: '',
  target_type: 'all', target_disease: [] as string[], target_tags: [] as number[], target_ids_text: ''
})
const jobFormRef = ref<FormInstance>()
const jobSubmitting = ref(false)
const jobRules: FormRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  channel: [{ required: true, message: '请选择渠道', trigger: 'change' }],
  template_id: [{ required: true, message: '请选择模板', trigger: 'change' }],
  target_type: [{ required: true, message: '请选择目标', trigger: 'change' }]
}
const channelTemplates = ref<any[]>([])
const availableTags = ref<any[]>([])

// Send confirm
const showSendConfirm = ref(false)
const sendConfirmJob = ref<any>(null)
const sendSubmitting = ref(false)

// Template dialog
const showTplDialog = ref(false)
const tplForm = reactive({ id: null as number | null, name: '', channel: 'sms', content: '', remark: '' })
const tplFormRef = ref<FormInstance>()
const tplSubmitting = ref(false)
const tplRules: FormRules = {
  name: [{ required: true, message: '请输入模板名称', trigger: 'blur' }],
  channel: [{ required: true, message: '请选择渠道', trigger: 'change' }],
  content: [{ required: true, message: '请输入模板内容', trigger: 'blur' }]
}

// ---- Helpers ----
function channelLabel(ch: string) {
  const map: Record<string, string> = { sms: '短信', wechat: '微信', app: 'APP推送', internal: '站内信' }
  return map[ch] || ch || '-'
}
function channelTagType(ch: string) {
  const map: Record<string, string> = { sms: 'primary', wechat: 'success', app: 'warning', internal: 'info' }
  return map[ch] || 'info'
}
function channelGradient(ch: string) {
  const map: Record<string, string> = { sms: 'linear-gradient(135deg, #F97316, #FB923C)', wechat: 'linear-gradient(135deg, #67C23A, #85ce61)', app: 'linear-gradient(135deg, #E6A23C, #ebb563)', internal: 'linear-gradient(135deg, #909399, #b1b3b8)' }
  return map[ch] || 'linear-gradient(135deg, #F97316, #FB923C)'
}
function channelIcon(ch: string) {
  const map: Record<string, any> = { sms: Message, wechat: ChatDotRound, app: Iphone, internal: Bell }
  return map[ch] || Message
}
function jobStatusLabel(s: string) {
  const map: Record<string, string> = { pending: '待发送', sending: '发送中', completed: '已完成', failed: '失败', cancelled: '已取消' }
  return map[s] || s
}
function jobStatusTagType(s: string) {
  const map: Record<string, string> = { pending: 'info', sending: 'warning', completed: 'success', failed: 'danger', cancelled: 'info' }
  return map[s] || 'info'
}
function highlightVariables(text: string): string {
  return text.replace(/\{\{([^}]+)\}\}/g, '<span class="var-highlight">{{$1}}</span>')
}
function insertVariable(name: string) {
  tplForm.content += `{{${name}}}`
}

// ---- API calls ----
async function loadStats() {
  try { const { data } = await http.get('/api/batch-message/stats'); Object.assign(stats, data) }
  catch { /* use defaults */ }
}

async function loadJobs() {
  jobsLoading.value = true
  try {
    const params: any = { page: jobPage.value, page_size: jobPageSize.value }
    if (jobSearch.value) params.keyword = jobSearch.value
    if (jobStatusFilter.value) params.status = jobStatusFilter.value
    if (jobDateRange.value?.length === 2) { params.start_date = jobDateRange.value[0]; params.end_date = jobDateRange.value[1] }
    const { data } = await http.get('/api/batch-message/jobs', { params })
    jobList.value = Array.isArray(data) ? data : (data.items || [])
    jobTotal.value = data.total || jobList.value.length
  } catch { jobList.value = [] }
  finally { jobsLoading.value = false }
}

async function loadTemplates() {
  templatesLoading.value = true
  try {
    const params: any = {}
    if (tplSearch.value) params.keyword = tplSearch.value
    if (tplChannelFilter.value) params.channel = tplChannelFilter.value
    const { data } = await http.get('/api/batch-message/templates', { params })
    templateList.value = Array.isArray(data) ? data : (data.items || [])
  } catch { templateList.value = [] }
  finally { templatesLoading.value = false }
}

async function loadChannelTemplates(channel: string) {
  try {
    const { data } = await http.get('/api/batch-message/templates', { params: { channel } })
    channelTemplates.value = Array.isArray(data) ? data : (data.items || [])
  } catch { channelTemplates.value = [] }
}

async function loadAvailableTags() {
  try {
    const { data } = await http.get('/api/patient-tag/tags')
    availableTags.value = Array.isArray(data) ? data : (data.items || [])
  } catch { availableTags.value = [] }
}

// ---- Job handlers ----
function handleCreateJob() {
  Object.assign(jobForm, { name: '', channel: 'sms', template_id: null, scheduled_at: '', target_type: 'all', target_disease: [], target_tags: [], target_ids_text: '' })
  loadChannelTemplates('sms')
  loadAvailableTags()
  showJobDialog.value = true
}
function handleJobChannelChange(ch: string) { jobForm.template_id = null; loadChannelTemplates(ch) }

function handleJobDetail(row: any) { ElMessage.info(`查看任务详情: ${row.name}`) }

function handleSendJob(row: any) { sendConfirmJob.value = row; showSendConfirm.value = true }

async function confirmSend() {
  if (!sendConfirmJob.value) return
  sendSubmitting.value = true
  try {
    await http.post(`/api/batch-message/jobs/${sendConfirmJob.value.id}/send`)
    ElMessage.success('任务已开始发送'); showSendConfirm.value = false; loadJobs(); loadStats()
  } catch { ElMessage.error('发送失败') }
  finally { sendSubmitting.value = false }
}

async function handleCancelJob(row: any) {
  await ElMessageBox.confirm('确定取消该发送任务？', '确认', { type: 'warning' })
  try { await http.post(`/api/batch-message/jobs/${row.id}/cancel`); ElMessage.success('已取消'); loadJobs(); loadStats() }
  catch { ElMessage.error('取消失败') }
}

async function handleDeleteJob(row: any) {
  await ElMessageBox.confirm('确定删除该任务？', '确认', { type: 'warning' })
  try { await http.delete(`/api/batch-message/jobs/${row.id}`); ElMessage.success('已删除'); loadJobs(); loadStats() }
  catch { ElMessage.error('删除失败') }
}

async function submitJobForm() {
  await jobFormRef.value?.validate()
  jobSubmitting.value = true
  try {
    const payload: any = { ...jobForm }
    if (jobForm.target_type === 'custom' && jobForm.target_ids_text) {
      payload.target_patient_ids = jobForm.target_ids_text.split('\n').map((s: string) => s.trim()).filter((s: string) => s)
    }
    delete payload.target_ids_text
    await http.post('/api/batch-message/jobs', payload)
    ElMessage.success('任务创建成功'); showJobDialog.value = false; loadJobs(); loadStats()
  } catch { ElMessage.error('创建失败') }
  finally { jobSubmitting.value = false }
}

// ---- Template handlers ----
function handleCreateTemplate() { Object.assign(tplForm, { id: null, name: '', channel: 'sms', content: '', remark: '' }); showTplDialog.value = true }
function handleEditTemplate(tpl: any) { Object.assign(tplForm, { id: tpl.id, name: tpl.name, channel: tpl.channel, content: tpl.content || '', remark: tpl.remark || '' }); showTplDialog.value = true }
async function handleCopyTemplate(tpl: any) {
  Object.assign(tplForm, { id: null, name: tpl.name + ' (副本)', channel: tpl.channel, content: tpl.content || '', remark: tpl.remark || '' })
  showTplDialog.value = true
}
async function handleDeleteTemplate(tpl: any) {
  await ElMessageBox.confirm(`确定删除模板"${tpl.name}"？`, '确认', { type: 'warning' })
  try { await http.delete(`/api/batch-message/templates/${tpl.id}`); ElMessage.success('已删除'); loadTemplates() }
  catch { ElMessage.error('删除失败') }
}
async function submitTplForm() {
  await tplFormRef.value?.validate()
  tplSubmitting.value = true
  try {
    if (tplForm.id) { await http.put(`/api/batch-message/templates/${tplForm.id}`, tplForm) }
    else { await http.post('/api/batch-message/templates', tplForm) }
    ElMessage.success(tplForm.id ? '修改成功' : '创建成功'); showTplDialog.value = false; loadTemplates()
  } catch { ElMessage.error('操作失败') }
  finally { tplSubmitting.value = false }
}

// ---- Tab switch ----
watch(activeTab, (tab) => {
  if (tab === 'jobs') loadJobs()
  else loadTemplates()
})

// ---- Auto filter ----
let pendingAction = ''
useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
  action: (v) => { pendingAction = v },
})

// ---- Init ----
onMounted(() => {
  loadJobs(); loadTemplates(); loadStats()
  if (pendingAction === 'create_job') { handleCreateJob(); pendingAction = '' }
  if (pendingAction === 'create_template') { handleCreateTemplate(); pendingAction = '' }
})
</script>

<style scoped>
.batch-message-page { padding: 0; }
.summary-row { margin-bottom: 20px; }
.summary-card { display: flex; align-items: center; padding: 20px; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { margin-left: 16px; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 13px; color: #909399; margin-top: 4px; }
.tab-toolbar { display: flex; align-items: center; }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }

/* Template cards */
.template-card { transition: all .2s; }
.template-card:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0, 0, 0, 0.08); }
.tpl-header { display: flex; align-items: center; margin-bottom: 12px; }
.tpl-channel-icon { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.tpl-info { margin-left: 10px; }
.tpl-name { font-weight: 600; font-size: 14px; color: #303133; margin-bottom: 4px; }
.tpl-content { font-size: 12px; color: #606266; line-height: 1.5; min-height: 56px; max-height: 56px; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; background: #f9f9fb; border-radius: 6px; padding: 8px 10px; margin-bottom: 10px; word-break: break-all; }
.tpl-footer { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #909399; margin-bottom: 8px; }
.tpl-usage { font-weight: 500; }
.tpl-actions { display: flex; gap: 4px; border-top: 1px solid #f0f0f0; padding-top: 8px; }

/* Variable highlight */
:deep(.var-highlight) { color: #F97316; font-weight: 600; background: #FFF7ED; padding: 1px 4px; border-radius: 3px; }
.tpl-preview-label { font-size: 12px; color: #909399; margin-top: 8px; margin-bottom: 4px; }
.tpl-preview { background: #f9f9fb; border-radius: 6px; padding: 10px 12px; font-size: 13px; line-height: 1.6; min-height: 60px; word-break: break-all; }
.variable-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.var-chip:hover { background: #FFF7ED; color: #F97316; }
.variable-hint { font-size: 13px; color: #909399; }
.variable-hint code { color: #F97316; background: #FFF7ED; padding: 2px 6px; border-radius: 3px; }

/* Send confirm */
.send-confirm-content { text-align: center; padding: 20px 0; }
.send-confirm-content h3 { margin: 0 0 16px 0; color: #303133; }
.send-confirm-content p { margin: 6px 0; color: #606266; font-size: 14px; }
.send-confirm-content strong { color: #303133; }
</style>
