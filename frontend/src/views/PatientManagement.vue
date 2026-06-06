<template>
  <div class="patient-mgmt">
    <!-- 统计卡片 -->
    <el-row :gutter="12" class="stat-cards">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.total }}</div>
          <div class="stat-label">总患者数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value diabetes">{{ stats.diabetes }}</div>
          <div class="stat-label">糖尿病</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value hypertension">{{ stats.hypertension }}</div>
          <div class="stat-label">高血压</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value both">{{ stats.both }}</div>
          <div class="stat-label">合并病种</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 搜索栏 + 筛选 -->
    <el-card shadow="never" class="filter-card">
      <el-form :inline="true" @submit.prevent="handleSearch">
        <el-form-item>
          <el-input
            v-model="filters.keyword"
            placeholder="搜索姓名/手机/身份证"
            clearable
            prefix-icon="Search"
            style="width: 220px"
            @clear="handleSearch"
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        <el-form-item>
          <el-select v-model="filters.disease_type" placeholder="病种" clearable @change="handleSearch">
            <el-option label="糖尿病" value="diabetes" />
            <el-option label="高血压" value="hypertension" />
            <el-option label="合并" value="both" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="filters.management_level" placeholder="管理级别" clearable @change="handleSearch">
            <el-option label="一级" value="一级" />
            <el-option label="二级" value="二级" />
            <el-option label="三级" value="三级" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-select v-model="filters.gender" placeholder="性别" clearable @change="handleSearch">
            <el-option label="男" value="M" />
            <el-option label="女" value="F" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 患者列表 -->
    <el-card shadow="never" class="table-card">
      <el-table
        :data="patients"
        v-loading="loading"
        stripe
        border
        @sort-change="handleSortChange"
      >
        <el-table-column prop="name" label="姓名" width="80" sortable="custom">
          <template #default="{ row }">
            <span class="patient-name">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="gender" label="性别" width="55" align="center">
          <template #default="{ row }">
            {{ row.gender === 'M' || row.gender === '男' ? '男' : row.gender === 'F' || row.gender === '女' ? '女' : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="age" label="年龄" width="55" align="center" sortable="custom" />
        <el-table-column prop="phone" label="手机号" width="115" show-overflow-tooltip />
        <el-table-column prop="id_card_no" label="身份证号" width="130" show-overflow-tooltip>
          <template #default="{ row }">
            {{ maskIdCard(row.id_card_no) }}
          </template>
        </el-table-column>
        <el-table-column prop="disease_type" label="疾病类型" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.disease_type === 'diabetes'" type="warning" size="small">糖尿病</el-tag>
            <el-tag v-else-if="row.disease_type === 'hypertension'" type="danger" size="small">高血压</el-tag>
            <el-tag v-else-if="row.disease_type === 'both'" type="primary" size="small">合并病种</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="insurance_type" label="医保类型" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.insurance_type" :type="insuranceTagType(row.insurance_type)" size="small" effect="dark">
              {{ insuranceLabel(row.insurance_type) }}
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="management_level" label="管理级别" width="80" sortable="custom">
          <template #default="{ row }">
            <el-tag v-if="row.management_level" :type="levelTagType(row.management_level)" size="small">
              {{ row.management_level }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="risk_level" label="风险" width="70" align="center">
          <template #default="{ row }">
            <span v-if="row.risk_level" :class="['risk-dot', `risk-${row.risk_level}`]">{{ riskLabel(row.risk_level) }}</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="managing_doctor" label="管理机构" width="100" show-overflow-tooltip />
        <el-table-column prop="enrollment_date" label="建档日期" width="95" sortable="custom" />
        <el-table-column prop="next_followup_date" label="下次随访" width="95">
          <template #default="{ row }">
            <span v-if="row.next_followup_date" :class="{ 'overdue': isOverdue(row.next_followup_date) }">
              {{ row.next_followup_date }}
            </span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="home_address" label="地址" min-width="120" show-overflow-tooltip />
        <el-table-column label="建档" width="70" align="center">
          <template #default="{ row }">
            <el-progress
              :percentage="Math.round((row.completed_steps / row.total_steps) * 100)"
              :stroke-width="6"
              :format="() => `${row.completed_steps}/${row.total_steps}`"
              style="width: 50px; display: inline-flex"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="enterWorkbench(row)">工作台</el-button>
            <el-button type="default" link size="small" @click="viewProfile(row)">档案</el-button>
            <el-button type="success" link size="small" @click="newFollowUp(row)">随访</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchPatients"
          @current-change="fetchPatients"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { patientMgmtAPI } from '@/api/index'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'
import type { PatientSummary } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const patients = ref<any[]>([])

const filters = reactive({
  keyword: '',
  disease_type: '',
  management_level: '',
  gender: '',
})

const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0,
})

const sortState = reactive({
  sort_by: 'name',
  sort_order: 'asc',
})

const stats = reactive({
  total: 0,
  diabetes: 0,
  hypertension: 0,
  both: 0,
})

const fetchPatients = async () => {
  loading.value = true
  try {
    const params: any = {
      page: pagination.page,
      page_size: pagination.pageSize,
      sort_by: sortState.sort_by,
      sort_order: sortState.sort_order,
    }
    if (filters.keyword) params.keyword = filters.keyword
    if (filters.disease_type) params.disease_type = filters.disease_type
    if (filters.management_level) params.management_level = filters.management_level
    if (filters.gender) params.gender = filters.gender

    const res: any = await patientMgmtAPI.list(params)
    patients.value = res.data || []
    pagination.total = res.total || 0
  } catch (e) {
    console.error('Failed to load patients:', e)
  } finally {
    loading.value = false
  }
}

const fetchStats = async () => {
  try {
    const [all, d, h, b] = await Promise.allSettled([
      patientMgmtAPI.list({ page: 1, page_size: 1 }),
      patientMgmtAPI.list({ page: 1, page_size: 1, disease_type: 'diabetes' }),
      patientMgmtAPI.list({ page: 1, page_size: 1, disease_type: 'hypertension' }),
      patientMgmtAPI.list({ page: 1, page_size: 1, disease_type: 'both' }),
    ])
    stats.total = all.status === 'fulfilled' ? (all.value as any).total : 0
    stats.diabetes = d.status === 'fulfilled' ? (d.value as any).total : 0
    stats.hypertension = h.status === 'fulfilled' ? (h.value as any).total : 0
    stats.both = b.status === 'fulfilled' ? (b.value as any).total : 0
  } catch {
    // 统计非关键，静默失败
  }
}

const handleSearch = () => {
  pagination.page = 1
  fetchPatients()
}

const handleReset = () => {
  filters.keyword = ''
  filters.disease_type = ''
  filters.management_level = ''
  filters.gender = ''
  pagination.page = 1
  fetchPatients()
}

const handleSortChange = ({ prop, order }: any) => {
  if (prop) {
    sortState.sort_by = prop
    sortState.sort_order = order === 'descending' ? 'desc' : 'asc'
  } else {
    sortState.sort_by = 'name'
    sortState.sort_order = 'asc'
  }
  fetchPatients()
}

const enterWorkbench = (row: any) => {
  const patient: PatientSummary = {
    id: row.id,
    name: row.name,
    gender: row.gender,
    age: row.age,
    phone: row.phone,
    disease_type: row.disease_type,
    management_level: row.management_level,
    risk_level: row.risk_level,
    diseases: row.diseases,
  }
  authStore.selectPatient(patient)
  router.push('/dashboard')
}

const viewProfile = (row: any) => {
  const patient: PatientSummary = {
    id: row.id,
    name: row.name,
    gender: row.gender,
    age: row.age,
    phone: row.phone,
    disease_type: row.disease_type,
    management_level: row.management_level,
    risk_level: row.risk_level,
    diseases: row.diseases,
  }
  authStore.selectPatient(patient)
  router.push('/patient-profile')
}

const newFollowUp = (row: any) => {
  const patient: PatientSummary = {
    id: row.id,
    name: row.name,
    gender: row.gender,
    age: row.age,
    phone: row.phone,
    disease_type: row.disease_type,
    management_level: row.management_level,
    risk_level: row.risk_level,
    diseases: row.diseases,
  }
  authStore.selectPatient(patient)
  router.push('/followup-records')
}

const levelTagType = (level: string) => {
  const map: Record<string, string> = { '一级': 'success', '二级': 'warning', '三级': 'danger' }
  return (map[level] || 'info') as any
}

const riskLabel = (level: string) => {
  const map: Record<string, string> = { low: '低危', medium: '中危', high: '高危', critical: '危急' }
  return map[level] || level
}

const insuranceTagType = (type: string) => {
  const map: Record<string, string> = {
    '职工医保': 'primary', '居民医保': 'success', '新农合': 'success',
    '自费': 'info', '公费': 'warning',
  }
  return (map[type] || 'info') as any
}

const insuranceLabel = (type: string) => type || '-'

const maskIdCard = (idCard: string | null) => {
  if (!idCard) return '-'
  if (idCard.length >= 15) return idCard.slice(0, 6) + '****' + idCard.slice(-4)
  return idCard
}

const isOverdue = (dateStr: string) => {
  return new Date(dateStr) < new Date()
}

const { applied } = useRouteAutoFilter({
  keyword: (v) => { filters.keyword = v },
  disease_type: (v) => { filters.disease_type = v },
}, {
  onApplied: () => handleSearch(),
})

onMounted(() => {
  if (!applied.value) fetchPatients()
  fetchStats()
})
</script>

<style scoped>
.patient-mgmt {
  max-width: 1600px;
}

.stat-cards {
  margin-bottom: 12px;
}

.stat-card {
  text-align: center;
}

.stat-card :deep(.el-card__body) {
  padding: 12px;
}

.stat-value {
  font-size: 26px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.stat-value.diabetes { color: #e6a23c; }
.stat-value.hypertension { color: #f56c6c; }
.stat-value.both { color: #F97316; }

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.filter-card {
  margin-bottom: 12px;
}

.filter-card :deep(.el-card__body) {
  padding: 12px 12px 0;
}

.table-card :deep(.el-card__body) {
  padding: 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  padding: 8px 12px;
}

.patient-name {
  color: #F97316;
  font-weight: 500;
  cursor: pointer;
}

.text-muted {
  color: #c0c4cc;
}

.risk-dot {
  font-size: 12px;
  font-weight: 500;
}

.risk-dot::before {
  content: '';
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 4px;
  vertical-align: middle;
}

.risk-dot.risk-low { color: #13a452; }
.risk-dot.risk-low::before { background-color: #13a452; }
.risk-dot.risk-medium { color: #c88415; }
.risk-dot.risk-medium::before { background-color: #c88415; }
.risk-dot.risk-high { color: #d9363e; }
.risk-dot.risk-high::before { background-color: #d9363e; }
.risk-dot.risk-critical { color: #8b0000; }
.risk-dot.risk-critical::before { background-color: #8b0000; }

.overdue {
  color: #f56c6c;
  font-weight: 500;
}
</style>
