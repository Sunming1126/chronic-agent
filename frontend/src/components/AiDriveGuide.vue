<template>
  <el-dialog
    v-model="visible"
    title=""
    width="580px"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    :show-close="false"
    class="ai-guide-dialog"
  >
    <!-- Step 1: 介绍 -->
    <div v-if="step === 1" class="guide-step">
      <div class="guide-hero">
        <div class="guide-hero-icon">
          <el-icon :size="48" color="#F97316"><MagicStick /></el-icon>
        </div>
        <h2>AI 智能助手已升级</h2>
        <p class="guide-subtitle">
          系统新增 AI 自动驱动功能，可以主动为您监测健康数据、发送提醒、推送宣教内容。
        </p>
      </div>

      <div class="guide-features">
        <div class="guide-feature" v-for="f in features" :key="f.key">
          <el-icon :size="20" :color="f.color"><component :is="f.icon" /></el-icon>
          <div>
            <div class="guide-feature-title">{{ f.title }}</div>
            <div class="guide-feature-desc">{{ f.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Step 2: 设置 -->
    <div v-if="step === 2" class="guide-step">
      <h3 style="margin: 0 0 8px 0">选择您需要的功能</h3>
      <p style="color: #909399; font-size: 13px; margin: 0 0 16px 0">
        您可以随时在「设置」中调整这些选项
      </p>

      <div class="guide-toggles">
        <div class="guide-toggle-item" v-for="f in features" :key="f.key">
          <div class="guide-toggle-info">
            <el-icon :size="18" :color="f.color"><component :is="f.icon" /></el-icon>
            <span>{{ f.title }}</span>
          </div>
          <el-switch v-model="prefs[f.key]" />
        </div>
      </div>

      <el-divider />

      <div class="guide-toggle-item" style="font-weight: 600">
        <div class="guide-toggle-info">
          <el-icon :size="18" color="#F97316"><MagicStick /></el-icon>
          <span>Chat 主动消息</span>
        </div>
        <el-switch v-model="prefs.proactive_chat" />
      </div>
      <div style="font-size: 12px; color: #909399; margin-left: 30px; margin-top: 4px">
        AI 会在聊天窗口主动发送健康简报和建议
      </div>
    </div>

    <template #footer>
      <div class="guide-footer">
        <el-button v-if="step === 2" @click="step = 1">上一步</el-button>
        <div style="flex: 1"></div>
        <el-button v-if="step === 1" @click="enableAll">全部开启</el-button>
        <el-button v-if="step === 1" type="primary" @click="step = 2">自定义选择</el-button>
        <el-button v-if="step === 2" type="primary" @click="handleComplete">完成设置</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { MagicStick, Sunrise, Bell, Promotion, Reading, Calendar, Warning } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { aiPreferenceAPI } from '@/api/index'
import { ElMessage } from 'element-plus'

const authStore = useAuthStore()
const visible = ref(false)
const step = ref(1)

const prefs = reactive({
  daily_summary: true,
  measurement_reminder: true,
  medication_reminder: true,
  education_push: true,
  follow_up_reminder: true,
  alert_escalation: true,
  proactive_chat: true,
})

const features = [
  { key: 'daily_summary', title: '每日健康巡检', desc: '每天早上自动分析您的健康数据并发送简报', icon: Sunrise, color: '#e6a23c' },
  { key: 'measurement_reminder', title: '测量提醒', desc: '未录入血糖/血压时自动提醒您测量', icon: Bell, color: '#F97316' },
  { key: 'medication_reminder', title: '服药提醒', desc: '按照用药计划定时提醒您按时服药', icon: Promotion, color: '#67c23a' },
  { key: 'education_push', title: '健康宣教', desc: '根据您的病种智能推送健康知识文章', icon: Reading, color: '#909399' },
  { key: 'follow_up_reminder', title: '随访提醒', desc: '随访计划到期或逾期时自动提醒', icon: Calendar, color: '#F97316' },
  { key: 'alert_escalation', title: '预警升级通知', desc: '异常数据未处理时自动升级并通知医护团队', icon: Warning, color: '#f56c6c' },
]

const enableAll = async () => {
  Object.keys(prefs).forEach(k => { (prefs as any)[k] = true })
  await saveAndClose()
}

const handleComplete = async () => {
  await saveAndClose()
}

const saveAndClose = async () => {
  try {
    const uid = authStore.userInfo?.id
    if (!uid) return
    await aiPreferenceAPI.update(uid, {
      auto_drive_enabled: true,
      ...prefs,
      guide_completed: true,
    })
    await aiPreferenceAPI.completeGuide(uid)
    visible.value = false
    ElMessage.success('AI 自动驱动已配置完成')
  } catch (e) {
    ElMessage.error('保存失败，请稍后重试')
  }
}

const checkGuide = async () => {
  const uid = authStore.userInfo?.id
  if (!uid) return
  try {
    const res: any = await aiPreferenceAPI.get(uid)
    if (!res.guide_completed) {
      visible.value = true
    }
  } catch {
    // 首次访问，显示引导
    visible.value = true
  }
}

onMounted(() => {
  checkGuide()
})

defineExpose({ checkGuide })
</script>

<style scoped>
.ai-guide-dialog :deep(.el-dialog__header) {
  display: none;
}

.ai-guide-dialog :deep(.el-dialog__body) {
  padding: 24px 32px 0;
}

.guide-step {
  min-height: 300px;
}

.guide-hero {
  text-align: center;
  margin-bottom: 24px;
}

.guide-hero-icon {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: linear-gradient(135deg, #FFF7ED, #FFEDD5);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
}

.guide-hero h2 {
  margin: 0 0 8px;
  font-size: 22px;
  color: #303133;
}

.guide-subtitle {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin: 0;
}

.guide-features {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.guide-feature {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 10px;
}

.guide-feature-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.guide-feature-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.guide-toggles {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.guide-toggle-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 8px;
  transition: background 0.2s;
}

.guide-toggle-item:hover {
  background: #f5f7fa;
}

.guide-toggle-info {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  color: #303133;
}

.guide-footer {
  display: flex;
  align-items: center;
}
</style>
