<template>
  <div class="followup-trace">
    <!-- Search Section -->
    <el-card shadow="hover">
      <template #header>
        <span class="card-title">患者随访溯源</span>
      </template>
      <el-row :gutter="16" align="middle">
        <el-col :span="8">
          <el-input
            v-model="searchQuery"
            placeholder="输入患者姓名或ID搜索"
            clearable
            size="large"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-col>
        <el-col :span="4">
          <el-button type="primary" size="large" @click="handleSearch">
            <el-icon><Search /></el-icon>搜索
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- Patient Info Card -->
    <el-card v-if="patientInfo" shadow="hover" style="margin-top: 20px;">
      <div class="patient-info-section">
        <el-avatar :size="64" style="background: #F97316; font-size: 24px;">
          {{ patientInfo.name.charAt(0) }}
        </el-avatar>
        <div class="patient-info-details">
          <div class="patient-info-name">{{ patientInfo.name }}</div>
          <div class="patient-info-meta">
            <el-descriptions :column="4" size="small" border>
              <el-descriptions-item label="性别">{{ patientInfo.gender }}</el-descriptions-item>
              <el-descriptions-item label="年龄">{{ patientInfo.age }}岁</el-descriptions-item>
              <el-descriptions-item label="联系电话">{{ patientInfo.phone }}</el-descriptions-item>
              <el-descriptions-item label="患者ID">{{ patientInfo.id }}</el-descriptions-item>
              <el-descriptions-item label="主要诊断">
                <el-tag type="danger" size="small">{{ patientInfo.diagnosis }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="管理医生">{{ patientInfo.doctor }}</el-descriptions-item>
              <el-descriptions-item label="建档日期">{{ patientInfo.enrollDate }}</el-descriptions-item>
              <el-descriptions-item label="随访次数">
                <span style="color: #F97316; font-weight: 600;">{{ timelineRecords.length }} 次</span>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </div>
    </el-card>

    <!-- Timeline -->
    <el-card v-if="patientInfo" shadow="hover" style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span class="card-title">随访记录时间线</span>
          <el-tag type="info">共 {{ timelineRecords.length }} 条记录</el-tag>
        </div>
      </template>

      <el-timeline>
        <el-timeline-item
          v-for="(record, index) in timelineRecords"
          :key="index"
          :timestamp="record.date"
          :type="timelineItemType(record.type)"
          :hollow="index > 0"
          placement="top"
          size="large"
        >
          <el-card shadow="hover" class="timeline-card">
            <div class="timeline-header">
              <div class="timeline-title-row">
                <el-tag :type="followUpTypeTag(record.type)" size="small" effect="dark">
                  {{ record.type }}
                </el-tag>
                <span class="timeline-operator">操作人: {{ record.operator }}</span>
              </div>
            </div>

            <div class="timeline-vitals" v-if="record.vitals">
              <div class="vitals-grid">
                <div v-if="record.vitals.bloodPressure" class="vital-item">
                  <span class="vital-label">血压</span>
                  <span class="vital-value">{{ record.vitals.bloodPressure }}</span>
                </div>
                <div v-if="record.vitals.glucose" class="vital-item">
                  <span class="vital-label">血糖</span>
                  <span class="vital-value">{{ record.vitals.glucose }}</span>
                </div>
                <div v-if="record.vitals.heartRate" class="vital-item">
                  <span class="vital-label">心率</span>
                  <span class="vital-value">{{ record.vitals.heartRate }}</span>
                </div>
                <div v-if="record.vitals.weight" class="vital-item">
                  <span class="vital-label">体重</span>
                  <span class="vital-value">{{ record.vitals.weight }}</span>
                </div>
                <div v-if="record.vitals.hba1c" class="vital-item">
                  <span class="vital-label">糖化血红蛋白</span>
                  <span class="vital-value">{{ record.vitals.hba1c }}</span>
                </div>
                <div v-if="record.vitals.temperature" class="vital-item">
                  <span class="vital-label">体温</span>
                  <span class="vital-value">{{ record.vitals.temperature }}</span>
                </div>
              </div>
            </div>

            <div class="timeline-notes">
              <el-icon><Document /></el-icon>
              <span>{{ record.notes }}</span>
            </div>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </el-card>

    <!-- Empty State -->
    <el-card v-if="searched && !patientInfo" shadow="hover" style="margin-top: 20px;">
      <el-empty description="未找到匹配的患者记录" :image-size="120" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Document } from '@element-plus/icons-vue'
import { followUpTraceAPI } from '@/api'

const searchQuery = ref('')
const searched = ref(false)

const patientInfo = ref<any>(null)

// Timeline type helpers
const timelineItemType = (type: string) => {
  const map: Record<string, string> = {
    '电话': 'primary',
    '上门': 'success',
    '在线': 'warning',
    '门诊': 'danger',
  }
  return map[type] || 'primary'
}

const followUpTypeTag = (type: string) => {
  const map: Record<string, string> = {
    '电话': '',
    '上门': 'success',
    '在线': 'warning',
    '门诊': 'danger',
  }
  return (map[type] || 'info') as any
}

const timelineRecords = ref<any[]>([])

const handleSearch = async () => {
  searched.value = true
  if (!searchQuery.value.trim()) {
    patientInfo.value = null
    ElMessage.warning('请输入搜索内容')
    return
  }
  try {
    // 搜索患者
    const results: any = await followUpTraceAPI.search(searchQuery.value)
    if (!results || results.length === 0) {
      patientInfo.value = null
      return
    }
    // 取第一个匹配结果
    const first = results[0]
    // 获取详细信息
    const pInfo: any = await followUpTraceAPI.patient(first.id)
    patientInfo.value = {
      id: `P${first.id}`,
      name: pInfo.name,
      gender: pInfo.gender,
      age: pInfo.age,
      phone: pInfo.phone,
      diagnosis: pInfo.disease_type || '',
      doctor: '',
      enrollDate: pInfo.diagnosis_date || '',
    }
    // 获取时间线
    const tlRes: any = await followUpTraceAPI.timeline(first.id)
    timelineRecords.value = (tlRes.data || []).map((e: any) => ({
      date: e.date,
      type: e.type,
      operator: e.operator,
      vitals: e.vitals || {},
      notes: e.notes || '',
    }))
    ElMessage.success('已找到患者记录')
  } catch {
    patientInfo.value = null
  }
}
</script>

<style scoped>
.followup-trace {
  padding: 0;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.patient-info-section {
  display: flex;
  align-items: flex-start;
  gap: 20px;
}

.patient-info-name {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 12px;
}

.patient-info-details {
  flex: 1;
}

.timeline-card {
  margin-bottom: 0;
}

.timeline-header {
  margin-bottom: 12px;
}

.timeline-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.timeline-operator {
  font-size: 13px;
  color: #909399;
}

.timeline-vitals {
  margin-bottom: 12px;
}

.vitals-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.vital-item {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 6px 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.vital-label {
  font-size: 12px;
  color: #909399;
}

.vital-value {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.timeline-notes {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  background: #fafafa;
  padding: 10px 14px;
  border-radius: 6px;
  border-left: 3px solid #F97316;
}

.timeline-notes .el-icon {
  margin-top: 3px;
  flex-shrink: 0;
  color: #909399;
}
</style>
