<template>
  <div class="key-population">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">重点人群分类管理</span>
        </div>
      </template>

      <!-- 统计卡片 -->
      <el-row :gutter="16">
        <el-col :span="4" :xs="12" v-for="item in statCards" :key="item.label">
          <el-card
            shadow="hover"
            class="stat-card"
            :class="{ 'stat-card-active': activeCategory === item.category }"
            @click="filterByCategory(item.category)"
          >
            <div class="stat-content">
              <el-icon :size="28" :color="item.color"><component :is="item.icon" /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ item.count }}</div>
                <div class="stat-label">{{ item.label }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 分类筛选 Tabs -->
      <el-tabs v-model="activeCategory" style="margin-top: 20px" @tab-change="handleTabChange">
        <el-tab-pane label="全部" name="all" />
        <el-tab-pane label="高血压人群" name="hypertension" />
        <el-tab-pane label="糖尿病人群" name="diabetes" />
        <el-tab-pane label="老年人" name="elderly" />
        <el-tab-pane label="孕产妇" name="maternal" />
        <el-tab-pane label="儿童" name="children" />
      </el-tabs>

      <!-- 数据表格 -->
      <el-table :data="filteredRecords" stripe style="width: 100%">
        <el-table-column prop="name" label="姓名" width="90" />
        <el-table-column prop="age" label="年龄" width="70" />
        <el-table-column prop="gender" label="性别" width="70" />
        <el-table-column label="分类标签" min-width="200">
          <template #default="{ row }">
            <el-tag
              v-for="tag in row.tags"
              :key="tag"
              :type="tagType(tag)"
              size="small"
              style="margin-right: 6px; margin-bottom: 4px"
            >
              {{ tag }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="风险等级" width="100">
          <template #default="{ row }">
            <el-tag :type="riskTagType(row.riskLevel)" size="small" effect="dark">
              {{ row.riskLevel }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="管理状态" width="100">
          <template #default="{ row }">
            <el-tag :type="mgmtTagType(row.mgmtStatus)" size="small">
              {{ row.mgmtStatus }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lastVisit" label="最近随访" width="120" />
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="viewProfile(row)">查看档案</el-button>
            <el-button type="success" link size="small" @click="addFollowUp(row)">新增随访</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, markRaw } from 'vue'
import { ElMessage } from 'element-plus'
import { User, FirstAidKit, Orange, Cherry, Coin } from '@element-plus/icons-vue'
import { keyPopulationAPI } from '@/api'

interface PopulationRecord {
  id: number
  name: string
  age: number
  gender: string
  tags: string[]
  categories: string[]
  riskLevel: string
  mgmtStatus: string
  lastVisit: string
}

const activeCategory = ref('all')

const iconMap: Record<string, any> = {
  'all': markRaw(User),
  'hypertension': markRaw(FirstAidKit),
  'diabetes': markRaw(Orange),
  'elderly': markRaw(Coin),
  'maternal': markRaw(Cherry),
}
const colorMap: Record<string, string> = {
  'all': '#F97316',
  'hypertension': '#f56c6c',
  'diabetes': '#e6a23c',
  'elderly': '#909399',
  'maternal': '#eb6ea5',
}

const statCards = ref<any[]>([])
const records = ref<PopulationRecord[]>([])
const filteredRecords = ref<PopulationRecord[]>([])

const loadCategories = async () => {
  try {
    const res: any = await keyPopulationAPI.categories()
    statCards.value = (res || []).map((c: any) => ({
      label: c.label,
      count: c.count,
      color: colorMap[c.category] || '#F97316',
      icon: iconMap[c.category] || markRaw(User),
      category: c.category,
    }))
  } catch {}
}

const loadList = async () => {
  try {
    const params: any = {}
    if (activeCategory.value !== 'all') {
      params.category = activeCategory.value
    }
    const res: any = await keyPopulationAPI.list(params)
    records.value = (res.data || []).map((r: any) => ({
      id: r.id,
      name: r.name,
      age: r.age,
      gender: r.gender,
      tags: r.tags || [],
      categories: r.categories || [],
      riskLevel: r.riskLevel,
      mgmtStatus: r.mgmtStatus,
      lastVisit: r.lastVisit || '',
    }))
    filteredRecords.value = records.value
  } catch {}
}

onMounted(() => {
  loadCategories()
  loadList()
})

const filterByCategory = (category: string) => {
  activeCategory.value = category
  loadList()
}

const handleTabChange = () => {
  loadList()
}

const tagType = (tag: string): any => {
  const map: Record<string, string> = {
    '高血压': 'danger',
    '糖尿病': 'warning',
    '老年人': 'info',
    '孕产妇': '',
    '儿童': 'success',
    '高血脂': 'danger',
    '冠心病': 'danger',
    '妊娠期糖尿病': 'warning',
    '肥胖': 'warning',
    '骨质疏松': 'info',
    '哮喘': '',
    '脑卒中': 'danger',
    '心包炎': 'danger',
  }
  return map[tag] || 'info'
}

const riskTagType = (level: string): any => {
  const map: Record<string, string> = { '高风险': 'danger', '中风险': 'warning', '低风险': 'success' }
  return map[level] || 'info'
}

const mgmtTagType = (status: string): any => {
  const map: Record<string, string> = { '规范管理': 'success', '加强管理': 'warning', '常规管理': 'info', '专案管理': 'danger' }
  return map[status] || 'info'
}

const viewProfile = (row: PopulationRecord) => {
  ElMessage.info(`查看 ${row.name} 的健康档案`)
}

const addFollowUp = async (row: PopulationRecord) => {
  try {
    await keyPopulationAPI.createFollowup(row.id, { follow_type: '电话随访' })
    ElMessage.success(`已为 ${row.name} 创建随访任务`)
  } catch {}
}
</script>

<style scoped>
.key-population {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.stat-card {
  cursor: pointer;
  height: 90px;
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-card-active {
  border-color: #F97316;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.3);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 100%;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 22px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}
</style>
