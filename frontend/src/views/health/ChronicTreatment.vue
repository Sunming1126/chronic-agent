<template>
  <div class="chronic-treatment">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">慢病规范诊治</span>
        </div>
      </template>

      <!-- 统计卡片 -->
      <el-row :gutter="16">
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><User /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.managedPatients }}</div>
                <div class="stat-label">在管患者</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#67c23a"><CircleCheck /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.standardRate }}%</div>
                <div class="stat-label">规范管理率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><TrendCharts /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.controlRate }}%</div>
                <div class="stat-label">控制达标率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#9b59b6"><FirstAidKit /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.medAdjustments }}</div>
                <div class="stat-label">用药调整数</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 患者列表 -->
      <el-table :data="patientRecords" stripe style="width: 100%; margin-top: 20px" v-loading="loading">
        <el-table-column prop="name" label="患者姓名" width="100" />
        <el-table-column label="疾病类型" width="160">
          <template #default="{ row }">
            <el-tag
              v-for="d in (row.diseases || [])"
              :key="d"
              :type="diseaseTagType(d)"
              size="small"
              style="margin-right: 4px"
            >
              {{ diseaseLabel(d) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="用药方案" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row._medications && row._medications.length">
              {{ row._medications.map((m: any) => `${m.name} ${m.dosage} ${m.frequency}`).join('；') }}
            </span>
            <span v-else class="text-muted">暂无用药</span>
          </template>
        </el-table-column>
        <el-table-column label="管理级别" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.management_level" :type="levelTagType(row.management_level)" size="small">
              {{ row.management_level }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="enrollment_date" label="建档日期" width="110" />
        <el-table-column prop="next_followup_date" label="下次随访" width="110" />
        <el-table-column label="控制状况" width="100">
          <template #default="{ row }">
            <el-tag :type="controlTagType(row._controlStatus)" size="small" effect="dark">
              {{ row._controlStatus || '未评估' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="openDrawer(row)">诊治详情</el-button>
            <el-button type="success" link size="small" @click="adjustMed(row)">调整用药</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50]"
          layout="total, sizes, prev, pager, next"
          @size-change="loadData"
          @current-change="loadData"
        />
      </div>
    </el-card>

    <!-- 详情抽屉 -->
    <el-drawer v-model="drawerVisible" :title="`${currentPatient?.name} - 诊治详情`" size="520px">
      <template v-if="currentPatient">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="患者姓名">{{ currentPatient.name }}</el-descriptions-item>
          <el-descriptions-item label="疾病类型">
            <el-tag
              v-for="d in (currentPatient.diseases || [])"
              :key="d"
              :type="diseaseTagType(d)"
              size="small"
              style="margin-right: 4px"
            >
              {{ diseaseLabel(d) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="用药方案">
            <div v-if="currentPatient._medications && currentPatient._medications.length">
              <div v-for="m in currentPatient._medications" :key="m.id" style="margin-bottom:4px">
                {{ m.name }} {{ m.dosage }} {{ m.frequency }}
                <el-tag v-if="m.purpose" size="small" type="info" style="margin-left:4px">{{ m.purpose }}</el-tag>
              </div>
            </div>
            <span v-else>暂无用药记录</span>
          </el-descriptions-item>
          <el-descriptions-item label="控制状况">
            <el-tag :type="controlTagType(currentPatient._controlStatus)" size="small" effect="dark">
              {{ currentPatient._controlStatus || '未评估' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="管理级别">{{ currentPatient.management_level || '-' }}</el-descriptions-item>
          <el-descriptions-item label="下次随访">{{ currentPatient.next_followup_date || '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-divider content-position="left">用药依从性（近7天）</el-divider>
        <div v-if="adherenceData">
          <el-progress :percentage="adherenceData.rate" :stroke-width="16"
            :color="adherenceData.rate >= 80 ? '#67c23a' : '#e6a23c'" />
          <div style="font-size:13px;color:#909399;margin-top:8px">
            应服 {{ adherenceData.total }} 次，实服 {{ adherenceData.taken }} 次
          </div>
        </div>
        <el-empty v-else description="暂无用药记录" :image-size="60" />
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { User, CircleCheck, TrendCharts, FirstAidKit } from '@element-plus/icons-vue'
import { patientMgmtAPI, medicationAPI } from '@/api/index'

const router = useRouter()
const authStore = useAuthStore()

const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const patientRecords = ref<any[]>([])

const summaryStats = reactive({
  managedPatients: 0,
  standardRate: 0,
  controlRate: 0,
  medAdjustments: 0,
})

const drawerVisible = ref(false)
const currentPatient = ref<any>(null)
const adherenceData = ref<any>(null)

const diseaseLabel = (d: string) => {
  const map: Record<string, string> = {
    diabetes: '糖尿病', hypertension: '高血压', '高血压': '高血压',
    '2型糖尿病': '2型糖尿病', '高血脂': '高血脂', '冠心病': '冠心病',
  }
  return map[d] || d
}

const diseaseTagType = (d: string): any => {
  const map: Record<string, string> = {
    '高血压': 'danger', hypertension: 'danger',
    '2型糖尿病': 'warning', diabetes: 'warning',
    '高血脂': 'warning', '冠心病': 'danger',
  }
  return map[d] || 'info'
}

const controlTagType = (status: string): any => {
  const map: Record<string, string> = {
    '达标': 'success', '部分达标': 'warning', '未达标': 'danger', '未评估': 'info',
  }
  return map[status] || 'info'
}

const levelTagType = (level: string): any => {
  const map: Record<string, string> = { '一级': 'success', '二级': 'warning', '三级': 'danger' }
  return (map[level] || 'info') as any
}

const loadData = async () => {
  loading.value = true
  try {
    const res: any = await patientMgmtAPI.list({
      page: page.value,
      page_size: pageSize.value,
    })
    const patients = res.data || []
    total.value = res.total || 0

    // 并行加载每个患者的用药信息
    const enriched = await Promise.all(
      patients.map(async (p: any) => {
        try {
          const medRes: any = await medicationAPI.list(p.id, true)
          const meds = medRes.data || medRes || []
          p._medications = Array.isArray(meds) ? meds : []
        } catch {
          p._medications = []
        }
        // 根据风险等级推算控制状况
        p._controlStatus = p.risk_level === 'low' ? '达标'
          : p.risk_level === 'medium' ? '部分达标'
          : p.risk_level === 'high' || p.risk_level === 'critical' ? '未达标'
          : '未评估'
        return p
      })
    )
    patientRecords.value = enriched

    // 更新统计
    summaryStats.managedPatients = total.value
    const controlled = enriched.filter(p => p._controlStatus === '达标').length
    const partialControlled = enriched.filter(p => p._controlStatus === '部分达标').length
    const withMeds = enriched.filter(p => p._medications.length > 0).length
    summaryStats.controlRate = enriched.length ? Math.round(controlled / enriched.length * 100) : 0
    summaryStats.standardRate = enriched.length ? Math.round((controlled + partialControlled) / enriched.length * 100) : 0
    summaryStats.medAdjustments = withMeds
  } catch (e) {
    console.error('加载失败:', e)
  } finally {
    loading.value = false
  }
}

const openDrawer = async (row: any) => {
  currentPatient.value = row
  drawerVisible.value = true
  adherenceData.value = null
  try {
    const res: any = await medicationAPI.getAdherence(row.id, 7)
    adherenceData.value = res.data || res
  } catch {
    adherenceData.value = null
  }
}

const adjustMed = (row: any) => {
  const patient = {
    id: row.id, name: row.name, gender: row.gender,
    age: row.age, phone: row.phone,
    disease_type: row.disease_type,
    management_level: row.management_level,
    risk_level: row.risk_level, diseases: row.diseases,
  }
  authStore.selectPatient(patient)
  router.push('/patient-profile')
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.chronic-treatment {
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
  height: 100px;
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 100%;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 26px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 2px;
}

.text-muted {
  color: #c0c4cc;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  padding: 12px 0 0;
}
</style>
