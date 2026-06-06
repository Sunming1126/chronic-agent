<template>
  <div class="ai-settings">
    <el-card shadow="never">
      <template #header>
        <div class="settings-header">
          <div>
            <h3>AI 自动驱动设置</h3>
            <p class="settings-desc">管理系统的 AI 自动化功能，控制自动提醒、巡检和推送</p>
          </div>
          <div class="settings-master">
            <span>总开关</span>
            <el-switch
              v-model="prefs.auto_drive_enabled"
              active-text="开启"
              inactive-text="关闭"
              @change="handleSave"
              :loading="saving"
            />
          </div>
        </div>
      </template>

      <div :class="['settings-body', { disabled: !prefs.auto_drive_enabled }]">
        <div class="settings-section">
          <h4>健康监测</h4>
          <div class="settings-items">
            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#e6a23c"><Sunrise /></el-icon>
                <div>
                  <div class="settings-item-title">每日健康巡检</div>
                  <div class="settings-item-desc">每天早上 8:00 自动分析健康数据，生成简报推送给您</div>
                </div>
              </div>
              <el-switch v-model="prefs.daily_summary" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>

            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#F97316"><Bell /></el-icon>
                <div>
                  <div class="settings-item-title">测量提醒</div>
                  <div class="settings-item-desc">每天 7:30 检查今日是否录入数据，未录入时推送提醒</div>
                </div>
              </div>
              <el-switch v-model="prefs.measurement_reminder" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>

            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#f56c6c"><Warning /></el-icon>
                <div>
                  <div class="settings-item-title">预警升级通知</div>
                  <div class="settings-item-desc">紧急预警超过 2 小时未处理自动升级，并通知医护团队</div>
                </div>
              </div>
              <el-switch v-model="prefs.alert_escalation" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>
          </div>
        </div>

        <el-divider />

        <div class="settings-section">
          <h4>用药与随访</h4>
          <div class="settings-items">
            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#67c23a"><Promotion /></el-icon>
                <div>
                  <div class="settings-item-title">服药提醒</div>
                  <div class="settings-item-desc">按照用药计划，今日未记录服药时推送提醒</div>
                </div>
              </div>
              <el-switch v-model="prefs.medication_reminder" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>

            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#F97316"><Calendar /></el-icon>
                <div>
                  <div class="settings-item-title">随访提醒</div>
                  <div class="settings-item-desc">随访计划即将到来（3天内）或已逾期时自动提醒</div>
                </div>
              </div>
              <el-switch v-model="prefs.follow_up_reminder" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>
          </div>
        </div>

        <el-divider />

        <div class="settings-section">
          <h4>智能推送</h4>
          <div class="settings-items">
            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#909399"><Reading /></el-icon>
                <div>
                  <div class="settings-item-title">健康宣教推送</div>
                  <div class="settings-item-desc">根据您的病种智能选择健康知识文章推送（7天内不重复）</div>
                </div>
              </div>
              <el-switch v-model="prefs.education_push" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>

            <div class="settings-item">
              <div class="settings-item-info">
                <el-icon :size="20" color="#F97316"><ChatDotRound /></el-icon>
                <div>
                  <div class="settings-item-title">Chat 主动消息</div>
                  <div class="settings-item-desc">AI 助手在聊天窗口主动发送健康简报和个性化建议</div>
                </div>
              </div>
              <el-switch v-model="prefs.proactive_chat" :disabled="!prefs.auto_drive_enabled" @change="handleSave" />
            </div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Sunrise, Bell, Warning, Promotion, Calendar, Reading, ChatDotRound } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { aiPreferenceAPI } from '@/api/index'
import { ElMessage } from 'element-plus'

const authStore = useAuthStore()
const sysUserId = computed(() => authStore.userInfo?.id)
const saving = ref(false)

const prefs = reactive({
  auto_drive_enabled: true,
  daily_summary: true,
  measurement_reminder: true,
  medication_reminder: true,
  education_push: true,
  follow_up_reminder: true,
  alert_escalation: true,
  proactive_chat: true,
})

const fetchPrefs = async () => {
  try {
    const res: any = await aiPreferenceAPI.get(sysUserId.value!)
    Object.assign(prefs, res)
  } catch { /* 使用默认值 */ }
}

const handleSave = async () => {
  saving.value = true
  try {
    await aiPreferenceAPI.update(sysUserId.value!, { ...prefs })
    ElMessage.success('设置已保存')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => { fetchPrefs() })
</script>

<style scoped>
.ai-settings {
  max-width: 800px;
  margin: 0 auto;
}

.settings-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.settings-header h3 {
  margin: 0 0 4px;
  font-size: 18px;
}

.settings-desc {
  margin: 0;
  color: #909399;
  font-size: 13px;
}

.settings-master {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.settings-body.disabled {
  opacity: 0.5;
  pointer-events: none;
}

.settings-section h4 {
  margin: 0 0 12px;
  font-size: 15px;
  color: #303133;
}

.settings-items {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.settings-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-radius: 10px;
  transition: background 0.2s;
}

.settings-item:hover {
  background: #f5f7fa;
}

.settings-item-info {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  flex: 1;
}

.settings-item-info > .el-icon {
  margin-top: 2px;
}

.settings-item-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.settings-item-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 3px;
  line-height: 1.5;
}
</style>
