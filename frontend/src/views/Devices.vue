<template>
  <div class="devices-page" v-loading="pageLoading">
    <div class="page-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
      <span style="font-size: 16px; font-weight: 600;">设备管理</span>
      <PatientSelector v-model="patientId" @change="onPatientChange" />
    </div>
    <!-- 操作栏 -->
    <div class="actions">
      <el-button type="primary" @click="showBindDialog">绑定设备</el-button>
      <el-button type="success" @click="handleSimulateUpload" :disabled="boundDevices.length === 0">模拟上传</el-button>
    </div>

    <!-- 设备列表 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8" v-for="device in devices" :key="device.id">
        <el-card class="device-card" shadow="hover">
          <div class="device-header">
            <span class="device-icon">{{ deviceTypeIcon(device.device_type) }}</span>
            <el-tag :type="statusTag(device.status)" size="small">{{ statusName(device.status) }}</el-tag>
          </div>
          <h3 class="device-name">{{ device.device_name }}</h3>
          <div class="device-info">
            <p>品牌: {{ device.brand || '--' }}</p>
            <p>序列号: {{ device.device_sn }}</p>
            <p>最后同步: {{ device.last_sync_at || '暂无' }}</p>
          </div>
          <div class="device-actions">
            <el-button size="small" type="danger" @click="handleUnbind(device)">解绑</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-if="devices.length === 0" description="暂无绑定设备" />

    <!-- 绑定设备对话框 -->
    <el-dialog v-model="bindDialogVisible" title="绑定设备" width="500px">
      <el-form :model="bindForm" label-width="100px">
        <el-form-item label="设备类型">
          <el-select v-model="bindForm.device_type" style="width: 100%;">
            <el-option label="血糖仪" value="glucometer" />
            <el-option label="血压计" value="bp_monitor" />
            <el-option label="体重秤" value="weight_scale" />
            <el-option label="运动手环" value="fitness_band" />
          </el-select>
        </el-form-item>
        <el-form-item label="设备名称">
          <el-input v-model="bindForm.device_name" placeholder="请输入设备名称" />
        </el-form-item>
        <el-form-item label="设备序列号">
          <el-input v-model="bindForm.device_sn" placeholder="请输入设备序列号" />
        </el-form-item>
        <el-form-item label="品牌">
          <el-input v-model="bindForm.brand" placeholder="请输入品牌" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="bindDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleBind">绑定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deviceAPI } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { usePatientContext } from '@/composables/usePatientContext'
import PatientSelector from '@/components/PatientSelector.vue'

const authStore = useAuthStore()
const { patientId, patient, setPatient } = usePatientContext({
  onPatientChange: (id) => { if (id) loadDevices() },
})
const onPatientChange = (p: any) => { setPatient(p) }
const pageLoading = ref(false)

const devices = ref<any[]>([])
const bindDialogVisible = ref(false)
const bindForm = ref({ device_type: 'glucometer', device_name: '', device_sn: '', brand: '' })

const boundDevices = computed(() => devices.value.filter(d => d.status === 'bound'))

const loadDevices = async () => {
  try {
    const res: any = await deviceAPI.list(patientId.value)
    devices.value = res.data || []
  } catch {}
}

const showBindDialog = () => {
  bindForm.value = { device_type: 'glucometer', device_name: '', device_sn: '', brand: '' }
  bindDialogVisible.value = true
}

const handleBind = async () => {
  try {
    await deviceAPI.bind({ user_id: patientId.value, ...bindForm.value })
    ElMessage.success('绑定成功')
    bindDialogVisible.value = false
    loadDevices()
  } catch { ElMessage.error('绑定失败') }
}

const handleUnbind = async (device: any) => {
  await ElMessageBox.confirm(`确定解绑设备 ${device.device_name}?`, '解绑设备')
  try {
    await deviceAPI.unbind(device.id)
    ElMessage.success('已解绑')
    loadDevices()
  } catch { ElMessage.error('解绑失败') }
}

const handleSimulateUpload = async () => {
  const device = boundDevices.value[0]
  if (!device) return
  const sampleData: Record<string, any> = {
    glucometer: { data_type: 'blood_glucose', value: 6.5, measurement_type: 'fasting' },
    bp_monitor: { data_type: 'blood_pressure', systolic: 125, diastolic: 82, heart_rate: 72 },
    weight_scale: { data_type: 'weight', value: 68.5, height: 170 },
    fitness_band: { data_type: 'exercise', steps: 8500, calories: 320, duration: 45 },
  }
  try {
    await deviceAPI.uploadData({
      device_sn: device.device_sn,
      ...sampleData[device.device_type] || sampleData.glucometer,
    })
    ElMessage.success('模拟上传成功')
  } catch { ElMessage.error('上传失败') }
}

const deviceTypeIcon = (type: string) => {
  return { glucometer: '血糖仪', bp_monitor: '血压计', weight_scale: '体重秤', fitness_band: '运动手环' }[type] || type
}

const statusTag = (status: string) => {
  return { bound: 'success', offline: 'info', unbound: 'danger' }[status] || 'info'
}

const statusName = (status: string) => {
  return { bound: '已绑定', offline: '离线', unbound: '未绑定' }[status] || status
}

onMounted(async () => {
  if (!patientId.value) return
  pageLoading.value = true
  try { await loadDevices() } finally { pageLoading.value = false }
})
</script>

<style scoped>
.devices-page { background: white; padding: 20px; border-radius: 4px; }
.actions { display: flex; gap: 12px; }
.device-card { margin-bottom: 20px; }
.device-header { display: flex; justify-content: space-between; align-items: center; }
.device-icon { font-size: 16px; font-weight: bold; color: #F97316; }
.device-name { margin: 12px 0 8px; font-size: 16px; }
.device-info p { margin: 4px 0; font-size: 13px; color: #909399; }
.device-actions { margin-top: 12px; }
</style>
