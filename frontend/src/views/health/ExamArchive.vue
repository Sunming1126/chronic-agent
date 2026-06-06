<template>
  <div class="exam-archive">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">体检档案管理</span>
        </div>
      </template>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <el-input
          v-model="keyword"
          placeholder="请输入姓名或报告编号"
          clearable
          style="width: 240px"
          @clear="handleSearch"
          @keyup.enter="handleSearch"
        />
        <el-button type="primary" style="margin-left: 12px" @click="handleSearch">
          <el-icon><Search /></el-icon>搜索
        </el-button>
        <el-button @click="handleReset">重置</el-button>
      </div>

      <!-- 数据表格 -->
      <el-table :data="records" stripe style="width: 100%; margin-top: 16px" v-loading="loading">
        <el-table-column prop="name" label="姓名" min-width="90" />
        <el-table-column prop="gender" label="性别" min-width="60" />
        <el-table-column prop="age" label="年龄" min-width="60" />
        <el-table-column prop="exam_date" label="体检日期" min-width="110" />
        <el-table-column prop="exam_type" label="体检类型" min-width="100" />
        <el-table-column label="血压" min-width="120">
          <template #default="{ row }">
            <span v-if="row.bp" :style="{ color: row.bp_abnormal ? '#f56c6c' : '' }">
              {{ row.bp }} mmHg
            </span>
            <span v-else style="color: #c0c4cc">—</span>
          </template>
        </el-table-column>
        <el-table-column label="空腹血糖" min-width="100">
          <template #default="{ row }">
            <span v-if="row.glucose" :style="{ color: row.glucose_abnormal ? '#f56c6c' : '' }">
              {{ row.glucose }} mmol/L
            </span>
            <span v-else style="color: #c0c4cc">—</span>
          </template>
        </el-table-column>
        <el-table-column label="BMI" min-width="70">
          <template #default="{ row }">
            <span v-if="row.bmi" :style="{ color: row.bmi_abnormal ? '#f56c6c' : '' }">
              {{ row.bmi }}
            </span>
            <span v-else style="color: #c0c4cc">—</span>
          </template>
        </el-table-column>
        <el-table-column label="异常项" min-width="70" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.abnormal_count > 0" type="danger" size="small">{{ row.abnormal_count }}</el-tag>
            <el-tag v-else type="success" size="small">0</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" min-width="90">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="90" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="showDetail(row)">查看详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchData"
          @current-change="fetchData"
        />
      </div>
    </el-card>

    <!-- 详情抽屉 -->
    <el-drawer v-model="detailVisible" :title="`${detailData?.name} - 体检详情`" size="700px" direction="rtl" destroy-on-close>
      <div v-loading="detailLoading">
        <template v-if="detailData">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="姓名">{{ detailData.name }}</el-descriptions-item>
            <el-descriptions-item label="性别">{{ detailData.gender }}</el-descriptions-item>
            <el-descriptions-item label="年龄">{{ detailData.age }} 岁</el-descriptions-item>
            <el-descriptions-item label="体检日期">{{ detailData.exam_date }}</el-descriptions-item>
            <el-descriptions-item label="体检类型">{{ detailData.exam_type }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="statusTagType(detailData.status)" size="small">{{ detailData.status }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>

          <!-- 体检综述 -->
          <template v-if="detailData.overview">
            <el-divider content-position="left">体检综述</el-divider>
            <p class="overview-text">{{ detailData.overview }}</p>
          </template>

          <!-- 明细表格 -->
          <el-divider content-position="left">检查明细</el-divider>
          <el-table :data="detailData.details" stripe size="small" max-height="400">
            <el-table-column prop="item_name" label="检查项" min-width="120" />
            <el-table-column prop="item_result" label="结果" min-width="100" show-overflow-tooltip />
            <el-table-column prop="reference_range" label="参考范围" min-width="100" show-overflow-tooltip />
            <el-table-column prop="unit" label="单位" min-width="60" />
            <el-table-column label="状态" min-width="60" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.is_abnormal === 1" type="danger" size="small">异常</el-tag>
                <el-tag v-else type="success" size="small">正常</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="check_doctor" label="检查医生" min-width="90" />
          </el-table>

          <!-- 医生建议 -->
          <template v-if="detailData.advice">
            <el-divider content-position="left">医生建议</el-divider>
            <p class="doctor-advice">{{ detailData.advice }}</p>
          </template>
        </template>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { examAPI } from '@/api'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const keyword = ref('')
let pendingAction = ''

const { applied } = useRouteAutoFilter({
  keyword: (v) => { keyword.value = v },
  action: (v) => { pendingAction = v },
}, {
  onApplied: () => handleSearch(),
})
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const records = ref<any[]>([])

const detailVisible = ref(false)
const detailLoading = ref(false)
const detailData = ref<any>(null)

const statusTagType = (status: string) => {
  const map: Record<string, string> = {
    '已完成': 'success',
    '报告生成中': 'warning',
    '待审核': 'info',
    '已取消': 'danger',
  }
  return (map[status] || 'info') as any
}

const fetchData = async () => {
  loading.value = true
  try {
    const res: any = await examAPI.list({
      keyword: keyword.value || undefined,
      page: page.value,
      page_size: pageSize.value,
    })
    records.value = res.data || []
    total.value = res.total || 0
    // 自动打开详情：搜索后如果有 view_detail action 且有结果，打开第一条
    if (pendingAction === 'view_detail' && records.value.length > 0) {
      showDetail(records.value[0])
      pendingAction = ''
    }
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  page.value = 1
  fetchData()
}

const handleReset = () => {
  keyword.value = ''
  page.value = 1
  fetchData()
}

const showDetail = async (row: any) => {
  detailVisible.value = true
  detailLoading.value = true
  detailData.value = null
  try {
    const res: any = await examAPI.detail(row.id)
    detailData.value = res.data
  } finally {
    detailLoading.value = false
  }
}

onMounted(() => {
  if (!applied.value) fetchData()
})
</script>

<style scoped>
.exam-archive {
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

.search-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.overview-text {
  color: #606266;
  line-height: 1.8;
  padding: 8px 12px;
  background: #f0f9eb;
  border-radius: 4px;
  margin: 0;
  white-space: pre-wrap;
  max-height: 200px;
  overflow-y: auto;
}

.doctor-advice {
  color: #606266;
  line-height: 1.8;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  margin: 0;
  white-space: pre-wrap;
  max-height: 300px;
  overflow-y: auto;
}
</style>
