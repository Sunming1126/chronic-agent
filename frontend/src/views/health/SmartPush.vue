<template>
  <div class="smart-push-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Message /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.todayPush }}</div>
            <div class="summary-label">今日推送</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><CircleCheck /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.successRate }}%</div>
            <div class="summary-label">推送成功率</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><Clock /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.pending }}</div>
            <div class="summary-label">待推送</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #909399, #a6a9ad);">
            <el-icon :size="28" color="#fff"><Setting /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ summaryData.autoRules }}</div>
            <div class="summary-label">自动推送规则</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Content -->
    <el-card style="margin-top: 20px;">
      <el-tabs v-model="activeTab">
        <!-- 推送记录 Tab -->
        <el-tab-pane label="推送记录" name="records">
          <div class="tab-toolbar">
            <el-select v-model="statusFilter" placeholder="推送状态" clearable style="width: 140px;">
              <el-option label="全部" value="" />
              <el-option label="成功" value="成功" />
              <el-option label="失败" value="失败" />
              <el-option label="待发送" value="待发送" />
            </el-select>
            <el-button type="primary" style="margin-left: 12px;" @click="handleNewPush">新建推送</el-button>
          </div>
          <el-table :data="pushRecords" stripe style="width: 100%; margin-top: 16px;" v-loading="recordsLoading">
            <el-table-column prop="receiver" label="接收人" width="100" />
            <el-table-column prop="content" label="推送内容" min-width="250" show-overflow-tooltip />
            <el-table-column label="推送方式" width="100" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="channelTag(row.channel)">{{ row.channel }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="pushStatusTag(row.status)">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="time" label="推送时间" width="170" />
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button v-if="row.status === '失败'" type="primary" link size="small" @click="handleRetry(row)">重试</el-button>
                <el-button type="info" link size="small" @click="handleViewDetail(row)">详情</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- 推送模板 Tab -->
        <el-tab-pane label="推送模板" name="templates">
          <div class="tab-toolbar">
            <el-button type="primary" @click="handleNewTemplate">新建模板</el-button>
          </div>
          <el-row :gutter="20" style="margin-top: 16px;">
            <el-col :span="8" v-for="tpl in pushTemplates" :key="tpl.id">
              <el-card shadow="hover" class="template-card">
                <div class="template-header">
                  <el-tag size="small" :type="templateTypeTag(tpl.type)">{{ tpl.type }}</el-tag>
                  <el-dropdown trigger="click">
                    <el-icon class="template-more"><MoreFilled /></el-icon>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item @click="handleDeleteTemplate(tpl)">删除</el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
                <h4 class="template-title">{{ tpl.name }}</h4>
                <p class="template-content">{{ tpl.content }}</p>
                <div class="template-footer">
                  <span>使用次数: {{ tpl.usedCount }}</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 规则设置 Tab -->
        <el-tab-pane label="规则设置" name="rules">
          <div class="tab-toolbar">
            <el-button type="primary" @click="handleNewRule">新建规则</el-button>
          </div>
          <el-table :data="pushRules" stripe style="width: 100%; margin-top: 16px;">
            <el-table-column prop="name" label="规则名称" min-width="160" />
            <el-table-column prop="trigger" label="触发条件" min-width="200" show-overflow-tooltip />
            <el-table-column prop="template" label="推送模板" width="160" />
            <el-table-column prop="channel" label="推送方式" width="100" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="channelTag(row.channel)">{{ row.channel }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90" align="center">
              <template #default="{ row }">
                <el-switch v-model="row.enabled" @change="handleToggleRule(row)" />
              </template>
            </el-table-column>
            <el-table-column prop="triggerCount" label="已触发" width="80" align="center" />
            <el-table-column label="操作" width="80" fixed="right">
              <template #default="{ row }">
                <el-button type="danger" link size="small" @click="handleDeleteRule(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Message, CircleCheck, Clock, Setting, MoreFilled } from '@element-plus/icons-vue'
import { smartPushAPI } from '@/api'

const activeTab = ref('records')
const statusFilter = ref('')
const recordsLoading = ref(false)

const summaryData = ref({ todayPush: 0, successRate: 100, pending: 0, autoRules: 0 })
const pushRecords = ref<any[]>([])
const pushTemplates = ref<any[]>([])
const pushRules = ref<any[]>([])

const channelTag = (ch: string) => ({ '短信': 'warning', '微信': 'success', 'APP': 'primary' }[ch] || 'info') as any
const pushStatusTag = (s: string) => ({ '成功': 'success', '失败': 'danger', '待发送': 'warning' }[s] || 'info') as any
const templateTypeTag = (t: string) => ({ '监测提醒': 'primary', '用药提醒': 'danger', '随访通知': 'warning', '预警通知': 'danger', '健康教育': 'success', '关怀问候': 'info' }[t] || 'info') as any

const loadSummary = async () => {
  try {
    const res: any = await smartPushAPI.summary()
    summaryData.value = res.data
  } catch (e) {}
}

const loadRecords = async () => {
  recordsLoading.value = true
  try {
    const res: any = await smartPushAPI.records({ status: statusFilter.value || undefined })
    pushRecords.value = res.data || []
  } finally {
    recordsLoading.value = false
  }
}

const loadTemplates = async () => {
  try {
    const res: any = await smartPushAPI.templates()
    pushTemplates.value = res.data || []
  } catch (e) {}
}

const loadRules = async () => {
  try {
    const res: any = await smartPushAPI.rules()
    pushRules.value = res.data || []
  } catch (e) {}
}

watch(statusFilter, () => loadRecords())

const handleNewPush = () => ElMessage.info('新建推送功能开发中')
const handleRetry = async (row: any) => {
  await smartPushAPI.retryRecord(row.id)
  ElMessage.success('重试成功')
  loadRecords()
  loadSummary()
}
const handleViewDetail = (row: any) => ElMessage.info(`推送内容: ${row.content?.slice(0, 50)}...`)
const handleNewTemplate = () => ElMessage.info('新建模板功能开发中')
const handleDeleteTemplate = async (tpl: any) => {
  await smartPushAPI.deleteTemplate(tpl.id)
  ElMessage.success('删除成功')
  loadTemplates()
}
const handleNewRule = () => ElMessage.info('新建规则功能开发中')
const handleToggleRule = async (rule: any) => {
  await smartPushAPI.toggleRule(rule.id)
  ElMessage.success(`${rule.name} 已${rule.enabled ? '启用' : '禁用'}`)
}
const handleDeleteRule = async (rule: any) => {
  await smartPushAPI.deleteRule(rule.id)
  ElMessage.success('删除成功')
  loadRules()
}

onMounted(() => {
  loadSummary()
  loadRecords()
  loadTemplates()
  loadRules()
})
</script>

<style scoped>
.smart-push-page { padding: 0; }
.summary-row { margin-bottom: 0; }
.summary-card { display: flex; align-items: center; padding: 0; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; gap: 16px; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { flex: 1; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 14px; color: #909399; margin-top: 4px; }
.tab-toolbar { display: flex; align-items: center; padding: 4px 0; }
.template-card { margin-bottom: 20px; transition: transform 0.2s; }
.template-card:hover { transform: translateY(-2px); }
.template-header { display: flex; justify-content: space-between; align-items: center; }
.template-more { cursor: pointer; color: #909399; }
.template-title { margin: 10px 0 6px; font-size: 15px; color: #303133; }
.template-content { font-size: 13px; color: #909399; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.template-footer { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; font-size: 12px; color: #c0c4cc; }
</style>
