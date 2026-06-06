<template>
  <div class="task-config">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(64, 158, 255, 0.1);">
              <el-icon :size="28" color="#F97316"><Collection /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.activeTasks }}</div>
              <div class="stat-label">活跃任务</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(230, 162, 60, 0.1);">
              <el-icon :size="28" color="#e6a23c"><Clock /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.dueToday }}</div>
              <div class="stat-label">今日到期</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(245, 108, 108, 0.1);">
              <el-icon :size="28" color="#f56c6c"><WarningFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.overdueTasks }}</div>
              <div class="stat-label">逾期任务</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" style="background: rgba(103, 194, 58, 0.1);">
              <el-icon :size="28" color="#67c23a"><CircleCheckFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ summaryStats.completionRate }}%</div>
              <div class="stat-label">完成率</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Task Table -->
    <el-card shadow="hover" style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span class="card-title">随访任务列表</span>
          <el-button type="primary" @click="showCreateDialog = true">
            <el-icon><Plus /></el-icon>新建任务
          </el-button>
        </div>
      </template>

      <el-table :data="taskList" stripe style="width: 100%;" size="default">
        <el-table-column prop="name" label="任务名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="diseaseType" label="疾病类型" width="120">
          <template #default="{ row }">
            <el-tag :type="diseaseTagType(row.diseaseType)" size="small">{{ row.diseaseType }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="frequency" label="随访频率" width="120" />
        <el-table-column prop="assignee" label="负责人" width="100" />
        <el-table-column prop="patientCount" label="患者数" width="80" align="center" />
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'warning'" size="small">
              {{ row.status === 'active' ? '进行中' : '已暂停' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button
              text
              :type="row.status === 'active' ? 'warning' : 'success'"
              size="small"
              @click="handleToggle(row)"
            >
              {{ row.status === 'active' ? '暂停' : '恢复' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Create Task Dialog -->
    <el-dialog v-model="showCreateDialog" title="新建随访任务" width="520px" destroy-on-close>
      <el-form :model="newTask" label-width="100px" label-position="right">
        <el-form-item label="任务名称">
          <el-input v-model="newTask.name" placeholder="请输入任务名称" />
        </el-form-item>
        <el-form-item label="疾病类型">
          <el-select v-model="newTask.diseaseType" placeholder="请选择疾病类型" style="width: 100%;">
            <el-option label="糖尿病" value="糖尿病" />
            <el-option label="高血压" value="高血压" />
            <el-option label="冠心病" value="冠心病" />
            <el-option label="慢阻肺" value="慢阻肺" />
            <el-option label="肾病" value="肾病" />
          </el-select>
        </el-form-item>
        <el-form-item label="随访频率">
          <el-select v-model="newTask.frequency" placeholder="请选择随访频率" style="width: 100%;">
            <el-option label="每周一次" value="每周一次" />
            <el-option label="每两周一次" value="每两周一次" />
            <el-option label="每月一次" value="每月一次" />
            <el-option label="每季度一次" value="每季度一次" />
          </el-select>
        </el-form-item>
        <el-form-item label="随访模板">
          <el-select v-model="newTask.template" placeholder="请选择随访模板" style="width: 100%;">
            <el-option label="标准随访模板" value="标准随访模板" />
            <el-option label="术后随访模板" value="术后随访模板" />
            <el-option label="慢病管理模板" value="慢病管理模板" />
            <el-option label="体检复查模板" value="体检复查模板" />
          </el-select>
        </el-form-item>
        <el-form-item label="负责人">
          <el-select v-model="newTask.assignee" placeholder="请选择负责人" style="width: 100%;">
            <el-option label="张医生" value="张医生" />
            <el-option label="李护士" value="李护士" />
            <el-option label="王管理师" value="王管理师" />
            <el-option label="刘营养师" value="刘营养师" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Collection, Clock, WarningFilled, CircleCheckFilled, Plus,
} from '@element-plus/icons-vue'
import { followUpTaskAPI } from '@/api'

const summaryStats = reactive({
  activeTasks: 0,
  dueToday: 0,
  overdueTasks: 0,
  completionRate: 0,
})

const diseaseTagType = (type: string) => {
  const map: Record<string, string> = {
    '糖尿病': 'warning',
    '高血压': 'danger',
    '冠心病': 'warning',
    '慢阻肺': 'info',
    '肾病': 'success',
  }
  return (map[type] || 'info') as any
}

const taskList = ref<any[]>([])

const loadStats = async () => {
  try {
    const res: any = await followUpTaskAPI.stats()
    Object.assign(summaryStats, res)
  } catch {}
}

const loadList = async () => {
  try {
    const res: any = await followUpTaskAPI.list()
    taskList.value = res.data || []
  } catch {}
}

onMounted(() => {
  loadStats()
  loadList()
})

const showCreateDialog = ref(false)
const newTask = reactive({
  name: '',
  diseaseType: '',
  frequency: '',
  template: '',
  assignee: '',
})

const handleCreate = async () => {
  if (!newTask.name || !newTask.diseaseType) {
    ElMessage.warning('请填写必要信息')
    return
  }
  try {
    await followUpTaskAPI.create({
      name: newTask.name,
      disease_type: newTask.diseaseType,
      follow_type: newTask.template || '电话随访',
      frequency: newTask.frequency,
      assignee_name: newTask.assignee,
    })
    showCreateDialog.value = false
    ElMessage.success('任务创建成功')
    newTask.name = ''
    newTask.diseaseType = ''
    newTask.frequency = ''
    newTask.template = ''
    newTask.assignee = ''
    loadStats()
    loadList()
  } catch {}
}

const handleEdit = (row: any) => {
  ElMessage.info(`编辑任务: ${row.name}`)
}

const handleToggle = async (row: any) => {
  try {
    const res: any = await followUpTaskAPI.toggle(row.id)
    row.status = row.status === 'active' ? 'paused' : 'active'
    ElMessage.success(res.message || '状态已切换')
    loadStats()
  } catch {}
}
</script>

<style scoped>
.task-config {
  padding: 0;
}

.summary-row {
  margin-bottom: 0;
}

.stat-card {
  height: 110px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
  height: 100%;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 26px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
</style>
