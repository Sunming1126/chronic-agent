<template>
  <div class="agent-audit-log">
    <div class="page-header">
      <h2>Agent 审计日志</h2>
    </div>

    <!-- 筛选区 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" @submit.prevent="loadData">
        <el-form-item label="会话ID">
          <el-input v-model="filters.session_id" placeholder="输入会话ID" clearable style="width: 200px" />
        </el-form-item>
        <el-form-item label="用户ID">
          <el-input-number v-model="filters.user_id" :min="1" placeholder="用户ID" controls-position="right" style="width: 130px" />
        </el-form-item>
        <el-form-item label="阶段">
          <el-select v-model="filters.stage" clearable placeholder="全部阶段" style="width: 150px">
            <el-option value="intent_route" label="意图路由" />
            <el-option value="tool_select" label="工具选择" />
            <el-option value="tool_exec" label="工具执行" />
            <el-option value="navigate" label="导航事件" />
            <el-option value="response" label="最终回复" />
          </el-select>
        </el-form-item>
        <el-form-item label="时间范围">
          <el-select v-model="filters.days" style="width: 120px">
            <el-option :value="1" label="今天" />
            <el-option :value="7" label="最近7天" />
            <el-option :value="30" label="最近30天" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadData">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 日志表格 -->
    <el-card shadow="never" class="table-card">
      <el-table :data="logs" v-loading="loading" stripe size="small" row-key="id">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="session_id" label="会话ID" width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <el-link type="primary" @click="filterBySession(row.session_id)">
              {{ row.session_id?.slice(0, 20) }}...
            </el-link>
          </template>
        </el-table-column>
        <el-table-column prop="user_id" label="用户ID" width="80" />
        <el-table-column prop="stage" label="阶段" width="120">
          <template #default="{ row }">
            <el-tag :type="stageType(row.stage)" size="small">{{ stageLabel(row.stage) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="详情" min-width="300">
          <template #default="{ row }">
            <el-text class="detail-text" truncated>{{ formatDetail(row.detail) }}</el-text>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="showDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-if="total > 0"
        class="pagination"
        background
        layout="total, prev, pager, next, sizes"
        :total="total"
        :page-size="pageSize"
        :current-page="page"
        :page-sizes="[20, 50, 100]"
        @current-change="(p: number) => { page = p; loadData() }"
        @size-change="(s: number) => { pageSize = s; page = 1; loadData() }"
      />
    </el-card>

    <!-- 详情对话框 -->
    <el-drawer v-model="detailVisible" title="审计日志详情" size="600px" direction="rtl">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="ID">{{ currentLog?.id }}</el-descriptions-item>
        <el-descriptions-item label="会话ID">{{ currentLog?.session_id }}</el-descriptions-item>
        <el-descriptions-item label="用户ID">{{ currentLog?.user_id }}</el-descriptions-item>
        <el-descriptions-item label="阶段">
          <el-tag :type="stageType(currentLog?.stage)" size="small">{{ stageLabel(currentLog?.stage) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="时间">{{ formatTime(currentLog?.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <div class="detail-json">
        <h4>详细信息</h4>
        <pre>{{ JSON.stringify(currentLog?.detail, null, 2) }}</pre>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import api from '@/api'

const loading = ref(false)
const logs = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const detailVisible = ref(false)
const currentLog = ref<any>(null)

const filters = reactive({
  session_id: '',
  user_id: undefined as number | undefined,
  stage: '',
  days: 7,
})

const stageMap: Record<string, { label: string; type: string }> = {
  intent_route: { label: '意图路由', type: 'primary' },
  tool_select: { label: '工具选择', type: 'success' },
  tool_exec: { label: '工具执行', type: 'warning' },
  navigate: { label: '导航事件', type: 'info' },
  response: { label: '最终回复', type: 'primary' },
}

function stageLabel(stage?: string) {
  return stageMap[stage || '']?.label || stage || '-'
}
function stageType(stage?: string) {
  return (stageMap[stage || '']?.type || 'info') as any
}

function formatDetail(detail: any) {
  if (!detail) return '-'
  return JSON.stringify(detail)
}

function formatTime(t?: string) {
  if (!t) return '-'
  return t.replace('T', ' ').slice(0, 19)
}

function filterBySession(sessionId: string) {
  filters.session_id = sessionId
  page.value = 1
  loadData()
}

function showDetail(row: any) {
  currentLog.value = row
  detailVisible.value = true
}

function resetFilters() {
  filters.session_id = ''
  filters.user_id = undefined
  filters.stage = ''
  filters.days = 7
  page.value = 1
  loadData()
}

async function loadData() {
  loading.value = true
  try {
    const params: any = {
      days: filters.days,
      page: page.value,
      page_size: pageSize.value,
    }
    if (filters.session_id) params.session_id = filters.session_id
    if (filters.user_id) params.user_id = filters.user_id
    if (filters.stage) params.stage = filters.stage

    const res = await api.get('/api/agent-stats/audit-logs', { params })
    const data = res.data || res
    logs.value = data.items || []
    total.value = data.total || 0
  } catch (e) {
    console.error('Failed to load audit logs:', e)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.agent-audit-log {
  padding: 20px;
}
.page-header {
  margin-bottom: 16px;
}
.page-header h2 {
  margin: 0;
  font-size: 20px;
}
.filter-card {
  margin-bottom: 16px;
}
.filter-card :deep(.el-card__body) {
  padding-bottom: 4px;
}
.table-card {
  margin-bottom: 20px;
}
.pagination {
  margin-top: 16px;
  justify-content: flex-end;
}
.detail-text {
  font-size: 12px;
  color: #606266;
}
.detail-json {
  margin-top: 16px;
}
.detail-json h4 {
  margin: 0 0 8px;
  font-size: 14px;
}
.detail-json pre {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  font-size: 12px;
  max-height: 400px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
