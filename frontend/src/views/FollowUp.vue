<template>
  <div class="follow-up" v-loading="pageLoading">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">随访记录</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <!-- 顶部搜索栏（溯源功能） -->
    <div class="trace-search-bar">
      <el-input
        v-model="traceKeyword"
        placeholder="搜索患者姓名或手机号查看随访历史"
        clearable
        size="default"
        style="width: 360px;"
        @keyup.enter="handleTraceSearch"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
        <template #append>
          <el-button :icon="Search" @click="handleTraceSearch" />
        </template>
      </el-input>
      <el-button v-if="traceMode" type="info" plain size="small" @click="exitTraceMode">
        返回当前患者
      </el-button>
    </div>

    <!-- 溯源患者信息卡 -->
    <div v-if="tracePatient" class="trace-patient-card">
      <el-avatar :size="48" style="background: #F97316; font-size: 20px;">
        {{ tracePatient.name?.charAt(0) }}
      </el-avatar>
      <div class="trace-patient-info">
        <div class="trace-patient-name">{{ tracePatient.name }}</div>
        <el-descriptions :column="4" size="small" border>
          <el-descriptions-item label="性别">{{ tracePatient.gender }}</el-descriptions-item>
          <el-descriptions-item label="年龄">{{ tracePatient.age }}岁</el-descriptions-item>
          <el-descriptions-item label="电话">{{ tracePatient.phone }}</el-descriptions-item>
          <el-descriptions-item label="病种">
            <el-tag size="small" type="danger">{{ tracePatient.disease_type || '—' }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </div>

    <el-tabs v-model="activeTab">
      <!-- 随访计划 -->
      <el-tab-pane label="随访计划" name="plans" :disabled="traceMode">
        <div class="tab-content">
          <div class="actions">
            <el-button type="primary" @click="showCreatePlanDialog">新建计划</el-button>
          </div>

          <el-row :gutter="20" style="margin-top: 16px;">
            <el-col :span="12" v-for="plan in plans" :key="plan.id">
              <el-card class="plan-card">
                <div class="plan-header">
                  <el-tag size="small">{{ diseaseTypeName(plan.disease_type) }}</el-tag>
                  <el-tag :type="planStatusTag(plan.status)" size="small">{{ planStatusName(plan.status) }}</el-tag>
                </div>
                <h3 class="plan-title">{{ plan.plan_name }}</h3>
                <div class="plan-info">
                  <p>频率: {{ plan.frequency }}</p>
                  <p>下次随访: {{ plan.next_follow_date || '待安排' }}</p>
                </div>
                <div class="plan-progress">
                  <span>完成进度: {{ plan.completed_visits || 0 }}/{{ plan.total_visits || 0 }}</span>
                  <el-progress
                    :percentage="plan.total_visits ? Math.round((plan.completed_visits || 0) / plan.total_visits * 100) : 0"
                    :stroke-width="10"
                    style="margin-top: 8px;"
                  />
                </div>
              </el-card>
            </el-col>
          </el-row>

          <el-empty v-if="plans.length === 0" description="暂无随访计划" />
        </div>
      </el-tab-pane>

      <!-- 随访记录 -->
      <el-tab-pane label="随访记录" name="records">
        <div class="tab-content">
          <div class="actions" v-if="!traceMode">
            <el-button type="warning" @click="getAiSuggestion()" :loading="aiLoading">
              <el-icon><MagicStick /></el-icon>
              AI随访建议
            </el-button>
            <el-button type="success" @click="startVoiceFollowUp">
              <el-icon><PhoneFilled /></el-icon>
              外呼随访
            </el-button>
            <el-button type="primary" @click="showCreateRecordDialog">录入随访</el-button>
          </div>

          <el-timeline style="margin-top: 20px;">
            <el-timeline-item
              v-for="record in displayRecords"
              :key="record.id || record.date"
              :timestamp="record.visit_date || record.date"
              :type="timelineItemType(record)"
              placement="top"
            >
              <el-card>
                <div class="record-header">
                  <el-tag size="small" :type="followUpTypeTagType(record)" effect="dark">
                    {{ recordTypeLabel(record) }}
                  </el-tag>
                  <span class="record-visitor">{{ record.visitor || record.operator || '' }}</span>
                  <el-tag :type="assessmentTag(record.assessment)" size="small" v-if="record.assessment">
                    {{ assessmentName(record.assessment) }}
                  </el-tag>
                  <el-tag v-if="record.source === 'call'" size="small" type="info">通话</el-tag>
                  <el-tag v-if="record.source === 'health_data'" size="small" type="info">数据</el-tag>
                </div>
                <div class="record-vitals" v-if="record.vital_signs || record.vitals">
                  <template v-for="(val, key) in (record.vital_signs || record.vitals)" :key="key">
                    <el-tag v-if="val" size="small" type="info">{{ vitalLabel(key as string) }}: {{ val }}</el-tag>
                  </template>
                </div>
                <div class="record-symptoms" v-if="symptomList(record.symptoms).length > 0">
                  <el-tag v-for="(s, idx) in symptomList(record.symptoms)" :key="idx" size="small" type="warning" style="margin: 2px;">{{ s }}</el-tag>
                </div>
                <p class="record-notes" v-if="record.notes">{{ record.notes }}</p>
              </el-card>
            </el-timeline-item>
          </el-timeline>

          <el-empty v-if="displayRecords.length === 0" description="暂无随访记录" />
        </div>
      </el-tab-pane>

      <!-- 时间线（溯源模式独有） -->
      <el-tab-pane v-if="traceMode" label="综合时间线" name="timeline">
        <div class="tab-content">
          <el-tag type="info" style="margin-bottom: 16px;">共 {{ timelineEvents.length }} 条记录</el-tag>
          <el-timeline>
            <el-timeline-item
              v-for="(evt, idx) in timelineEvents"
              :key="idx"
              :timestamp="evt.date"
              :type="timelineEventType(evt.type)"
              :hollow="idx > 0"
              placement="top"
              size="large"
            >
              <el-card shadow="hover" class="timeline-card">
                <div class="timeline-header-row">
                  <el-tag :type="followUpEventTagType(evt.type)" size="small" effect="dark">{{ evt.type }}</el-tag>
                  <span class="timeline-operator">{{ evt.operator }}</span>
                </div>
                <div class="timeline-vitals" v-if="evt.vitals && Object.keys(evt.vitals).length">
                  <div v-for="(val, key) in evt.vitals" :key="key" class="vital-chip">
                    <span class="vital-label">{{ vitalLabel(key as string) }}</span>
                    <span class="vital-value">{{ val }}</span>
                  </div>
                </div>
                <div class="timeline-notes" v-if="evt.notes">
                  <el-icon><Document /></el-icon>
                  <span>{{ evt.notes }}</span>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-if="timelineEvents.length === 0" description="暂无记录" />
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 新建计划对话框 -->
    <el-drawer v-model="planDialogVisible" title="新建随访计划" size="600px" direction="rtl">
      <el-form :model="planForm" label-width="100px">
        <el-form-item label="病种">
          <el-select v-model="planForm.disease_type" style="width: 100%;" @change="onDiseaseTypeChange">
            <el-option label="高血压" value="hypertension" />
            <el-option label="糖尿病" value="diabetes" />
            <el-option label="冠心病" value="chd" />
            <el-option label="COPD" value="copd" />
          </el-select>
        </el-form-item>
        <el-form-item label="计划名称">
          <el-input v-model="planForm.plan_name" placeholder="请输入计划名称" />
        </el-form-item>
        <el-form-item label="随访频率">
          <el-input v-model="planForm.frequency" placeholder="如: 每月1次" />
        </el-form-item>
        <el-form-item label="总访次数">
          <el-input-number v-model="planForm.total_visits" :min="1" :max="52" />
        </el-form-item>
        <el-form-item label="开始日期">
          <el-date-picker v-model="planForm.start_date" type="date" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="planDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreatePlan">创建</el-button>
      </template>
    </el-drawer>

    <!-- 录入随访对话框 -->
    <el-drawer v-model="recordDialogVisible" title="录入随访记录" size="700px" direction="rtl">
      <el-form :model="recordForm" label-width="120px">
        <el-form-item label="关联计划">
          <el-select v-model="recordForm.plan_id" style="width: 100%;">
            <el-option v-for="p in plans" :key="p.id" :label="p.plan_name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="随访类型">
          <el-select v-model="recordForm.visit_type" style="width: 100%;">
            <el-option label="门诊" value="clinic" />
            <el-option label="电话" value="phone" />
            <el-option label="上门" value="onsite" />
          </el-select>
        </el-form-item>
        <el-form-item label="随访人">
          <el-input v-model="recordForm.visitor" placeholder="请输入随访人" />
        </el-form-item>

        <el-divider>生命体征</el-divider>
        <el-form-item label="血压">
          <el-input v-model="recordForm.vital_signs.blood_pressure" placeholder="如 120/80" />
        </el-form-item>
        <el-form-item label="血糖(mmol/L)">
          <el-input v-model="recordForm.vital_signs.glucose" placeholder="如 6.5" />
        </el-form-item>
        <el-form-item label="体重(kg)">
          <el-input v-model="recordForm.vital_signs.weight" placeholder="如 68" />
        </el-form-item>
        <el-form-item label="心率(次/分)">
          <el-input v-model="recordForm.vital_signs.heart_rate" placeholder="如 72" />
        </el-form-item>

        <el-divider>症状</el-divider>
        <el-form-item label="症状">
          <el-checkbox-group v-model="recordForm.symptoms">
            <el-checkbox label="头晕">头晕</el-checkbox>
            <el-checkbox label="头痛">头痛</el-checkbox>
            <el-checkbox label="胸闷">胸闷</el-checkbox>
            <el-checkbox label="心悸">心悸</el-checkbox>
            <el-checkbox label="乏力">乏力</el-checkbox>
            <el-checkbox label="口渴多饮">口渴多饮</el-checkbox>
            <el-checkbox label="视物模糊">视物模糊</el-checkbox>
            <el-checkbox label="肢体麻木">肢体麻木</el-checkbox>
          </el-checkbox-group>
        </el-form-item>

        <el-divider>生活方式</el-divider>
        <el-form-item label="吸烟">
          <el-radio-group v-model="recordForm.lifestyle.smoking">
            <el-radio label="yes">是</el-radio>
            <el-radio label="no">否</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="运动频率">
          <el-radio-group v-model="recordForm.lifestyle.exercise_freq">
            <el-radio label="none">不运动</el-radio>
            <el-radio label="low">偶尔</el-radio>
            <el-radio label="moderate">适量</el-radio>
            <el-radio label="high">经常</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="饮食依从">
          <el-radio-group v-model="recordForm.lifestyle.diet_compliance">
            <el-radio label="good">好</el-radio>
            <el-radio label="fair">一般</el-radio>
            <el-radio label="poor">差</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-divider>用药评估</el-divider>
        <el-form-item label="依从性">
          <el-radio-group v-model="recordForm.medication_review.adherence">
            <el-radio label="good">好</el-radio>
            <el-radio label="fair">一般</el-radio>
            <el-radio label="poor">差</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="副作用">
          <el-input v-model="recordForm.medication_review.side_effects" placeholder="请描述药物副作用（如有）" />
        </el-form-item>

        <el-divider>评估</el-divider>
        <el-form-item label="病情评估">
          <el-radio-group v-model="recordForm.assessment">
            <el-radio label="improved">好转</el-radio>
            <el-radio label="stable">稳定</el-radio>
            <el-radio label="worsened">恶化</el-radio>
            <el-radio label="critical">危急</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.notes" type="textarea" :rows="3" placeholder="请输入备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateRecord">保存</el-button>
      </template>
    </el-drawer>

    <!-- AI随访建议对话框 -->
    <el-drawer v-model="showAiSuggestion" title="AI随访建议" size="600px" direction="rtl">
      <div class="ai-suggestion" v-loading="aiLoading">
        <div v-if="aiSuggestionText" style="white-space: pre-wrap; line-height: 1.8;">
          {{ aiSuggestionText }}
        </div>
        <div v-else-if="!aiLoading" style="text-align: center; color: #909399;">
          正在生成建议...
        </div>
      </div>
    </el-drawer>

    <!-- 外呼随访对话框 -->
    <el-drawer v-model="voiceDialogVisible" title="电话外呼随访" size="900px" direction="rtl"
      :close-on-click-modal="false" @close="onVoiceDialogClose">
      <div class="voice-dialog-body">
        <!-- 上半部分：通话面板 + 转写 -->
        <div class="voice-top-row">
          <!-- 左侧：通话面板 + 音频上传 -->
          <div class="voice-call-section">
            <CallPanel
              :patient-phone="voicePatientPhone"
              :operator-email="voiceOperatorEmail"
              @call-started="onVoiceCallStarted"
              @call-ended="onVoiceCallEnded"
              @error="onVoiceCallError"
            />
            <div
              class="audio-upload-zone-dialog"
              :class="{ 'drag-over': audioDragOverDialog }"
              @dragover.prevent="audioDragOverDialog = true"
              @dragleave="audioDragOverDialog = false"
              @drop.prevent="onAudioDropDialog"
              @click="triggerAudioInputDialog"
            >
              <input ref="audioInputRefDialog" type="file"
                accept=".wav,.mp3,.m4a,.flac,.ogg,.amr,.wma"
                style="display:none" @change="onAudioFileSelectedDialog" />
              <template v-if="audioUploadingDialog">
                <el-icon class="is-loading" :size="20" color="#F97316"><Loading /></el-icon>
                <span class="upload-hint">上传中...</span>
              </template>
              <template v-else>
                <el-icon :size="20" color="#909399"><Headset /></el-icon>
                <span class="upload-hint">拖入或点击上传音频文件测试 ASR</span>
              </template>
            </div>
          </div>

          <!-- 右侧：转写区 -->
          <div class="voice-transcript-section">
            <div class="section-title-dialog">对话转写</div>
            <div v-if="voiceComposable.voiceStep.value === 'idle'" class="transcript-placeholder">
              拨打电话后将自动转写对话内容
            </div>
            <div v-if="voiceComposable.voiceStep.value === 'processing'" class="transcript-processing">
              <el-steps :active="voiceComposable.processingStep.value" direction="vertical" :space="50">
                <el-step title="获取录音" :status="voiceComposable.processingStep.value > 0 ? 'finish' : 'process'" />
                <el-step title="语音识别" :status="voiceComposable.processingStep.value > 1 ? 'finish' : voiceComposable.processingStep.value === 1 ? 'process' : 'wait'" />
                <el-step title="AI 提取" :status="voiceComposable.processingStep.value > 2 ? 'finish' : voiceComposable.processingStep.value === 2 ? 'process' : 'wait'" />
              </el-steps>
              <div class="processing-hint">{{ voiceComposable.processingHint.value }}</div>
            </div>
            <div v-if="voiceComposable.voiceStep.value === 'done' || voiceComposable.voiceStep.value === 'extracted'" class="transcript-editor">
              <el-input v-model="voiceComposable.voiceTranscript.value" type="textarea" :rows="8" resize="vertical" />
              <el-button type="primary" plain size="small" style="margin-top:8px;"
                @click="voiceComposable.doReExtract()" :loading="voiceComposable.reExtractLoading.value">重新提取</el-button>
            </div>
            <div v-if="voiceComposable.voiceStep.value === 'failed'" class="transcript-failed">
              <el-result icon="warning" title="处理失败" :sub-title="voiceComposable.voiceErrorMsg.value">
                <template #extra>
                  <el-button type="primary" @click="voiceComposable.retryProcessing()">重试</el-button>
                </template>
              </el-result>
            </div>
          </div>
        </div>

        <!-- 下半部分：AI 提取结果 -->
        <div v-if="voiceComposable.voiceStep.value === 'extracted'" class="voice-extract-section">
          <el-divider>AI 提取结果（请核对后保存）</el-divider>
          <el-form :model="recordForm" label-width="100px" class="extract-form">
            <el-row :gutter="20">
              <el-col :span="6">
                <el-form-item label="血压">
                  <el-input v-model="recordForm.vital_signs.blood_pressure" placeholder="如 130/85" />
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="血糖">
                  <el-input v-model="recordForm.vital_signs.glucose" placeholder="mmol/L" />
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="体重">
                  <el-input v-model="recordForm.vital_signs.weight" placeholder="kg" />
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="心率">
                  <el-input v-model="recordForm.vital_signs.heart_rate" placeholder="次/分" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="症状">
              <el-checkbox-group v-model="recordForm.symptoms">
                <el-checkbox label="头晕">头晕</el-checkbox>
                <el-checkbox label="头痛">头痛</el-checkbox>
                <el-checkbox label="胸闷">胸闷</el-checkbox>
                <el-checkbox label="心悸">心悸</el-checkbox>
                <el-checkbox label="乏力">乏力</el-checkbox>
                <el-checkbox label="口渴多饮">口渴多饮</el-checkbox>
                <el-checkbox label="视物模糊">视物模糊</el-checkbox>
                <el-checkbox label="肢体麻木">肢体麻木</el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="病情评估">
                  <el-radio-group v-model="recordForm.assessment">
                    <el-radio label="improved">好转</el-radio>
                    <el-radio label="stable">稳定</el-radio>
                    <el-radio label="worsened">恶化</el-radio>
                    <el-radio label="critical">危急</el-radio>
                  </el-radio-group>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="关联计划">
                  <el-select v-model="recordForm.plan_id" style="width: 100%;" placeholder="选择计划">
                    <el-option v-for="p in plans" :key="p.id" :label="p.plan_name" :value="p.id" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="备注">
              <el-input v-model="recordForm.notes" type="textarea" :rows="2" placeholder="补充信息" />
            </el-form-item>
          </el-form>
        </div>
      </div>
      <template #footer>
        <el-button @click="voiceDialogVisible = false">取消</el-button>
        <el-button v-if="voiceComposable.voiceStep.value === 'extracted'" type="primary" @click="handleVoiceSave">
          确认保存
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick, PhoneFilled, Loading, Headset, Search, Document } from '@element-plus/icons-vue'
import { followUpAPI, voiceCallAPI, followUpTraceAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import { useVoiceCall } from '@/composables/useVoiceCall'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'
import CallPanel from '@/components/CallPanel.vue'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: async (id) => {
    if (id) {
      pageLoading.value = true
      try {
        await Promise.allSettled([loadPlans(), loadRecords(), loadTemplates()])
      } finally {
        pageLoading.value = false
      }
    }
  },
})
const onPatientChange = (p: any) => { setPatient(p) }
const voiceComposable = useVoiceCall()
const activeTab = ref('plans')

let pendingAction = ''
useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
  action: (v) => { pendingAction = v },
})
const pageLoading = ref(false)

const plans = ref<any[]>([])
const records = ref<any[]>([])
const templates = ref<any[]>([])

// ==================== 溯源功能 ====================

const traceKeyword = ref('')
const traceMode = ref(false)
const tracePatient = ref<any>(null)
const tracePatientId = ref<number | null>(null)
const timelineEvents = ref<any[]>([])

const handleTraceSearch = async () => {
  if (!traceKeyword.value.trim()) {
    ElMessage.warning('请输入搜索内容')
    return
  }
  try {
    const results: any = await followUpTraceAPI.search(traceKeyword.value)
    if (!results || results.length === 0) {
      ElMessage.warning('未找到匹配的患者')
      return
    }
    const first = results[0]
    const pInfo: any = await followUpTraceAPI.patient(first.id)
    tracePatient.value = pInfo
    tracePatientId.value = first.id
    traceMode.value = true
    activeTab.value = 'records'

    // 加载该患者的随访记录
    const recordsRes: any = await followUpAPI.getRecords(first.id)
    records.value = recordsRes.data || []

    // 加载时间线
    const tlRes: any = await followUpTraceAPI.timeline(first.id)
    timelineEvents.value = tlRes.data || []

    ElMessage.success(`已找到患者: ${pInfo.name}`)
  } catch {
    ElMessage.error('搜索失败')
  }
}

const exitTraceMode = () => {
  traceMode.value = false
  tracePatient.value = null
  tracePatientId.value = null
  timelineEvents.value = []
  traceKeyword.value = ''
  activeTab.value = 'plans'
  if (patientId.value) {
    loadRecords()
  }
}

/** 合并显示：正常模式用 records，溯源模式也用 records */
const displayRecords = computed(() => records.value)

// ==================== 原有功能（保持不变） ====================

const planDialogVisible = ref(false)
const planForm = ref<any>({
  disease_type: 'hypertension',
  plan_name: '',
  frequency: '',
  total_visits: 12,
  start_date: null,
})

const recordDialogVisible = ref(false)
const recordForm = ref<any>({
  plan_id: null,
  visit_type: 'clinic',
  visitor: '',
  vital_signs: { blood_pressure: '', glucose: '', weight: '', heart_rate: '' },
  symptoms: [],
  lifestyle: { smoking: 'no', exercise_freq: 'moderate', diet_compliance: 'good' },
  medication_review: { adherence: 'good', side_effects: '' },
  assessment: 'stable',
  notes: '',
})

const loadPlans = async () => {
  try {
    const res: any = await followUpAPI.getPlans(patientId.value)
    plans.value = res.data || []
  } catch {}
}

const loadRecords = async () => {
  try {
    const res: any = await followUpAPI.getRecords(patientId.value)
    records.value = res.data || []
  } catch {}
}

const loadTemplates = async () => {
  try {
    const res: any = await followUpAPI.getTemplates()
    templates.value = res.data || []
  } catch {}
}

// AI随访建议
const aiLoading = ref(false)
const showAiSuggestion = ref(false)
const aiSuggestionText = ref('')

const getAiSuggestion = async (recordId?: number) => {
  aiLoading.value = true
  showAiSuggestion.value = true
  aiSuggestionText.value = ''
  try {
    const res: any = await followUpAPI.aiSuggest({
      user_id: patientId.value,
      ...(recordId ? { record_id: recordId } : {}),
    })
    aiSuggestionText.value = res.data?.suggestion || '暂无建议'
  } catch {
    ElMessage.error('获取AI建议失败')
    aiSuggestionText.value = '获取建议失败，请稍后重试'
  } finally {
    aiLoading.value = false
  }
}

const showCreatePlanDialog = () => {
  planForm.value = { disease_type: 'hypertension', plan_name: '', frequency: '', total_visits: 12, start_date: null }
  planDialogVisible.value = true
}

const onDiseaseTypeChange = () => {
  const tmpl = templates.value.find((t: any) => t.disease_type === planForm.value.disease_type)
  if (tmpl) {
    planForm.value.plan_name = tmpl.plan_name || ''
    planForm.value.frequency = tmpl.frequency || ''
    planForm.value.total_visits = tmpl.total_visits || 12
  }
}

const handleCreatePlan = async () => {
  try {
    await followUpAPI.createPlan({ user_id: patientId.value, ...planForm.value })
    ElMessage.success('创建成功')
    planDialogVisible.value = false
    loadPlans()
  } catch { ElMessage.error('创建失败') }
}

const showCreateRecordDialog = () => {
  recordForm.value = {
    plan_id: plans.value.length > 0 ? plans.value[0].id : null,
    visit_type: 'clinic',
    visitor: '',
    vital_signs: { blood_pressure: '', glucose: '', weight: '', heart_rate: '' },
    symptoms: [],
    lifestyle: { smoking: 'no', exercise_freq: 'moderate', diet_compliance: 'good' },
    medication_review: { adherence: 'good', side_effects: '' },
    assessment: 'stable',
    notes: '',
  }
  recordDialogVisible.value = true
}

const symptomList = (symptoms: any): string[] => {
  if (!symptoms) return []
  if (Array.isArray(symptoms)) return symptoms
  if (symptoms.items && Array.isArray(symptoms.items)) return symptoms.items
  return []
}

const handleCreateRecord = async () => {
  try {
    await followUpAPI.createRecord({
      user_id: patientId.value,
      plan_id: recordForm.value.plan_id,
      visit_type: recordForm.value.visit_type,
      visitor: recordForm.value.visitor,
      visit_date: new Date().toISOString().slice(0, 10),
      vital_signs: recordForm.value.vital_signs,
      symptoms: { items: recordForm.value.symptoms },
      lifestyle: recordForm.value.lifestyle,
      medication_review: recordForm.value.medication_review,
      assessment: recordForm.value.assessment,
      notes: recordForm.value.notes,
    })
    ElMessage.success('录入成功')
    recordDialogVisible.value = false
    loadRecords()
    loadPlans()
  } catch { ElMessage.error('录入失败') }
}

const diseaseTypeName = (type: string) => {
  return { hypertension: '高血压', diabetes: '糖尿病', chd: '冠心病', copd: 'COPD' }[type] || type
}

const planStatusTag = (status: string) => {
  return { active: 'primary', completed: 'success', cancelled: 'info' }[status] || 'info'
}

const planStatusName = (status: string) => {
  return { active: '进行中', completed: '已完成', cancelled: '已取消' }[status] || status
}

const assessmentTag = (assessment: string) => {
  return { improved: 'success', stable: 'info', worsened: 'warning', critical: 'danger' }[assessment] || 'info'
}

const assessmentName = (assessment: string) => {
  return { improved: '好转', stable: '稳定', worsened: '恶化', critical: '危急' }[assessment] || assessment
}

const vitalLabel = (key: string) => {
  const map: Record<string, string> = {
    blood_pressure: '血压', bloodPressure: '血压',
    glucose: '血糖', weight: '体重',
    heart_rate: '心率', heartRate: '心率',
    hba1c: '糖化', temperature: '体温',
  }
  return map[key] || key
}

const recordTypeLabel = (record: any) => {
  if (record.source === 'call') return '电话'
  if (record.source === 'health_data') return '数据'
  const map: Record<string, string> = {
    phone: '电话', onsite: '上门', home: '上门', online: '在线',
    clinic: '门诊', scheduled: '门诊',
  }
  return map[record.visit_type] || record.visit_type || '门诊'
}

const timelineItemType = (record: any) => {
  if (record.source === 'call') return 'primary'
  if (record.source === 'health_data') return 'info'
  const map: Record<string, string> = { phone: 'primary', onsite: 'success', home: 'success', clinic: 'danger' }
  return map[record.visit_type] || 'info'
}

const followUpTypeTagType = (record: any) => {
  if (record.source === 'call') return 'primary'
  if (record.source === 'health_data') return 'info'
  const map: Record<string, string> = { phone: 'primary', onsite: 'success', home: 'success', online: 'warning', clinic: 'danger' }
  return (map[record.visit_type] || 'info') as any
}

const timelineEventType = (type: string) => {
  return ({ '电话': 'primary', '上门': 'success', '在线': 'warning', '门诊': 'danger', '数据': 'info' }[type] || 'primary')
}

const followUpEventTagType = (type: string) => {
  return ({ '电话': 'primary', '上门': 'success', '在线': 'warning', '门诊': 'danger', '数据': 'info' }[type] || 'info') as any
}

// ==================== 外呼随访 ====================
const voiceDialogVisible = ref(false)
const voicePatientPhone = ref('')
const voiceOperatorEmail = ref('')
const audioDragOverDialog = ref(false)
const audioUploadingDialog = ref(false)
const audioInputRefDialog = ref<HTMLInputElement>()

const startVoiceFollowUp = () => {
  voiceComposable.reset()
  const patientInfo = authStore.currentPatient || authStore.patientInfo
  voicePatientPhone.value = patientInfo?.phone || ''
  voiceOperatorEmail.value = authStore.userInfo?.email || authStore.userInfo?.username || ''
  recordForm.value = {
    plan_id: plans.value.length > 0 ? plans.value[0].id : null,
    visit_type: 'phone',
    visitor: authStore.userInfo?.name || authStore.userInfo?.username || '',
    vital_signs: { blood_pressure: '', glucose: '', weight: '', heart_rate: '' },
    symptoms: [],
    lifestyle: { smoking: 'no', exercise_freq: 'moderate', diet_compliance: 'good' },
    medication_review: { adherence: 'good', side_effects: '' },
    assessment: 'stable',
    notes: '',
  }
  voiceDialogVisible.value = true
}

const onVoiceCallStarted = () => {}

const onVoiceCallEnded = async (sessionId: string, duration: number) => {
  await voiceComposable.handleCallFinished({
    tcccSessionId: sessionId,
    patientId: patientId.value,
    planId: recordForm.value.plan_id || undefined,
    duration,
    operatorName: recordForm.value.visitor,
    phone: voicePatientPhone.value,
  })
}

const onVoiceCallError = (msg: string) => ElMessage.warning(msg)

// Watch extracted data to apply to form
watch(() => voiceComposable.extractedData.value, (data) => {
  if (!data) return
  if (data.vital_signs) {
    recordForm.value.vital_signs.blood_pressure = data.vital_signs.blood_pressure || ''
    recordForm.value.vital_signs.glucose = data.vital_signs.glucose || ''
    recordForm.value.vital_signs.weight = data.vital_signs.weight || ''
    recordForm.value.vital_signs.heart_rate = data.vital_signs.heart_rate || ''
  }
  if (Array.isArray(data.symptoms)) recordForm.value.symptoms = data.symptoms
  if (data.lifestyle) {
    recordForm.value.lifestyle.smoking = data.lifestyle.smoking || 'no'
    recordForm.value.lifestyle.exercise_freq = data.lifestyle.exercise_freq || 'moderate'
    recordForm.value.lifestyle.diet_compliance = data.lifestyle.diet_compliance || 'good'
  }
  if (data.medication_review) {
    recordForm.value.medication_review.adherence = data.medication_review.adherence || 'good'
    recordForm.value.medication_review.side_effects = data.medication_review.side_effects || ''
  }
  if (data.assessment) recordForm.value.assessment = data.assessment
  if (data.notes) recordForm.value.notes = data.notes
})

// Dialog audio upload handlers
const triggerAudioInputDialog = () => audioInputRefDialog.value?.click()

const onAudioDropDialog = (e: DragEvent) => {
  audioDragOverDialog.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) handleAudioUploadDialog(file)
}

const onAudioFileSelectedDialog = (e: Event) => {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) handleAudioUploadDialog(file)
  if (audioInputRefDialog.value) audioInputRefDialog.value.value = ''
}

const handleAudioUploadDialog = async (file: File) => {
  const allowed = ['.wav', '.mp3', '.m4a', '.flac', '.ogg', '.amr', '.wma']
  const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase()
  if (!allowed.includes(ext)) {
    ElMessage.warning(`不支持的格式，请上传: ${allowed.join(', ')}`)
    return
  }
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.warning('文件过大，最大 50MB')
    return
  }
  audioUploadingDialog.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('patient_id', String(patientId.value))
    if (recordForm.value.plan_id) formData.append('plan_id', String(recordForm.value.plan_id))
    formData.append('operator_name', recordForm.value.visitor || '')
    const res: any = await voiceCallAPI.uploadAudio(formData)
    ElMessage.success('音频已上传，正在识别...')
    voiceComposable.startProcessing(res.data?.session_id, res.data?.call_log_id)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '上传失败')
  } finally {
    audioUploadingDialog.value = false
  }
}

const handleVoiceSave = async () => {
  try {
    await followUpAPI.createRecord({
      user_id: patientId.value,
      plan_id: recordForm.value.plan_id,
      visit_type: 'phone',
      visitor: recordForm.value.visitor,
      visit_date: new Date().toISOString().slice(0, 10),
      vital_signs: recordForm.value.vital_signs,
      symptoms: { items: recordForm.value.symptoms },
      lifestyle: recordForm.value.lifestyle,
      medication_review: recordForm.value.medication_review,
      assessment: recordForm.value.assessment,
      notes: recordForm.value.notes,
    })
    ElMessage.success('随访记录保存成功')
    voiceDialogVisible.value = false
    loadRecords()
    loadPlans()
  } catch {
    ElMessage.error('保存失败')
  }
}

const onVoiceDialogClose = () => {
  voiceComposable.stopPolling()
}

onMounted(async () => {
  if (patientId.value) {
    pageLoading.value = true
    try {
      await Promise.allSettled([loadPlans(), loadRecords(), loadTemplates()])
    } finally {
      pageLoading.value = false
    }
  }
  if (pendingAction) {
    const actionMap: Record<string, () => void> = {
      create_plan: () => showCreatePlanDialog(),
      create_record: () => showCreateRecordDialog(),
    }
    actionMap[pendingAction]?.()
    pendingAction = ''
  }
})
</script>

<style scoped>
.follow-up { background: white; padding: 20px; border-radius: 4px; }

/* 溯源搜索栏 */
.trace-search-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.trace-patient-card {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 16px;
}

.trace-patient-info { flex: 1; }
.trace-patient-name { font-size: 18px; font-weight: 700; color: #303133; margin-bottom: 10px; }

/* tabs */
.tab-content { padding: 16px 0; }
.actions { display: flex; align-items: center; justify-content: flex-end; gap: 12px; }
.plan-card { margin-bottom: 20px; }
.plan-header { display: flex; gap: 8px; }
.plan-title { margin: 12px 0 8px; font-size: 16px; }
.plan-info p { margin: 4px 0; font-size: 13px; color: #909399; }
.plan-progress { margin-top: 12px; font-size: 13px; color: #606266; }
.record-header { display: flex; align-items: center; gap: 12px; }
.record-visitor { font-size: 13px; color: #909399; }
.record-vitals { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
.record-symptoms { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 8px; }
.record-notes { margin-top: 8px; font-size: 13px; color: #606266; }

/* 时间线 */
.timeline-card { margin-bottom: 0; }
.timeline-header-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.timeline-operator { font-size: 13px; color: #909399; }
.timeline-vitals { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.vital-chip { background: #f5f7fa; border-radius: 6px; padding: 4px 10px; display: flex; align-items: center; gap: 4px; }
.vital-label { font-size: 12px; color: #909399; }
.vital-value { font-size: 13px; font-weight: 600; color: #303133; }
.timeline-notes {
  display: flex; align-items: flex-start; gap: 8px;
  font-size: 13px; color: #606266; line-height: 1.6;
  background: #fafafa; padding: 8px 12px; border-radius: 6px; border-left: 3px solid #F97316;
}
.timeline-notes .el-icon { margin-top: 3px; flex-shrink: 0; color: #909399; }

/* 外呼随访对话框 */
.voice-dialog-body { min-height: 300px; }
.voice-top-row { display: flex; gap: 20px; min-height: 280px; }
.voice-call-section {
  flex: 0 0 260px;
  border: 1px solid #EBEEF5;
  border-radius: 8px;
  background: #FAFAFA;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.audio-upload-zone-dialog {
  width: 100%; padding: 12px 16px;
  border-top: 1px dashed #DCDFE6;
  display: flex; align-items: center; justify-content: center; gap: 6px;
  cursor: pointer; transition: all 0.2s;
}
.audio-upload-zone-dialog:hover { background: #FFF7ED; }
.audio-upload-zone-dialog.drag-over { background: #FFEDD5; border-top-color: #F97316; }
.upload-hint { font-size: 12px; color: #909399; }
.voice-transcript-section {
  flex: 1; border: 1px solid #EBEEF5; border-radius: 8px;
  padding: 16px; display: flex; flex-direction: column;
}
.section-title-dialog { font-size: 14px; font-weight: 600; color: #303133; margin-bottom: 12px; }
.transcript-placeholder { flex: 1; display: flex; align-items: center; justify-content: center; color: #C0C4CC; }
.transcript-processing { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; }
.processing-hint { font-size: 13px; color: #909399; animation: pulse 1.5s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
.transcript-editor { flex: 1; display: flex; flex-direction: column; }
.transcript-failed { flex: 1; display: flex; align-items: center; justify-content: center; }
.voice-extract-section { margin-top: 8px; }
.extract-form :deep(.el-form-item) { margin-bottom: 12px; }
</style>
