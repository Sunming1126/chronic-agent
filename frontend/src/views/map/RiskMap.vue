<template>
  <div class="risk-map-page">
    <el-row :gutter="20">
      <!-- Left: Map Area -->
      <el-col :span="18">
        <el-card class="map-card">
          <template #header>
            <div class="map-header">
              <span class="page-title">健康风险地图</span>
              <div class="map-controls">
                <el-select v-model="riskFilter" placeholder="风险等级" clearable style="width: 130px; margin-right: 12px;">
                  <el-option label="全部" value="" />
                  <el-option label="高危" value="高危" />
                  <el-option label="中危" value="中危" />
                  <el-option label="低危" value="低危" />
                </el-select>
                <el-select v-model="diseaseFilter" placeholder="疾病类型" clearable style="width: 130px;">
                  <el-option label="全部" value="" />
                  <el-option label="糖尿病" value="糖尿病" />
                  <el-option label="高血压" value="高血压" />
                  <el-option label="冠心病" value="冠心病" />
                  <el-option label="慢阻肺" value="慢阻肺" />
                </el-select>
              </div>
            </div>
          </template>
          <div ref="mapChartRef" class="map-chart"></div>
          <!-- Legend -->
          <div class="map-legend">
            <div class="legend-item">
              <span class="legend-dot" style="background: #F56C6C;"></span>
              <span>高危</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot" style="background: #E6A23C;"></span>
              <span>中危</span>
            </div>
            <div class="legend-item">
              <span class="legend-dot" style="background: #67C23A;"></span>
              <span>低危</span>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- Right: Stats Panel -->
      <el-col :span="6">
        <!-- Summary Stats -->
        <el-card class="stats-card">
          <template #header><span class="stats-title">风险概览</span></template>
          <div class="stat-item danger">
            <div class="stat-value">{{ stats.highRisk }}</div>
            <div class="stat-label">高危患者</div>
            <el-progress :percentage="stats.highRiskPct" :stroke-width="6" color="#F56C6C" :show-text="false" />
          </div>
          <div class="stat-item warning">
            <div class="stat-value">{{ stats.mediumRisk }}</div>
            <div class="stat-label">中危患者</div>
            <el-progress :percentage="stats.mediumRiskPct" :stroke-width="6" color="#E6A23C" :show-text="false" />
          </div>
          <div class="stat-item success">
            <div class="stat-value">{{ stats.lowRisk }}</div>
            <div class="stat-label">低危患者</div>
            <el-progress :percentage="stats.lowRiskPct" :stroke-width="6" color="#67C23A" :show-text="false" />
          </div>
          <el-divider />
          <div class="stat-item total">
            <div class="stat-value">{{ stats.total }}</div>
            <div class="stat-label">管理总人数</div>
          </div>
        </el-card>

        <!-- Region Ranking -->
        <el-card class="stats-card" style="margin-top: 16px;">
          <template #header><span class="stats-title">区域高危排名</span></template>
          <div v-for="(region, idx) in regionRanking" :key="region.name" class="rank-item">
            <span class="rank-index" :class="{ top: idx < 3 }">{{ idx + 1 }}</span>
            <span class="rank-name">{{ region.name }}</span>
            <span class="rank-value">{{ region.highCount }}人</span>
          </div>
        </el-card>

        <!-- Recent Alerts -->
        <el-card class="stats-card" style="margin-top: 16px;">
          <template #header><span class="stats-title">最新预警</span></template>
          <div v-for="alert in recentAlerts" :key="alert.id" class="alert-item">
            <el-tag size="small" :type="alert.level === '高危' ? 'danger' : 'warning'">{{ alert.level }}</el-tag>
            <span class="alert-name">{{ alert.name }}</span>
            <span class="alert-desc">{{ alert.desc }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts'

const mapChartRef = ref<HTMLDivElement>()
let mapChart: echarts.ECharts | null = null

const riskFilter = ref('')
const diseaseFilter = ref('')

// ---- Mock Data ----

const stats = ref({
  total: 3568,
  highRisk: 342,
  mediumRisk: 876,
  lowRisk: 2350,
  highRiskPct: 9.6,
  mediumRiskPct: 24.6,
  lowRiskPct: 65.8,
})

const regionRanking = ref([
  { name: '朝阳区', highCount: 68 },
  { name: '海淀区', highCount: 55 },
  { name: '丰台区', highCount: 48 },
  { name: '东城区', highCount: 42 },
  { name: '西城区', highCount: 38 },
  { name: '通州区', highCount: 32 },
  { name: '大兴区', highCount: 28 },
  { name: '昌平区', highCount: 21 },
])

const recentAlerts = ref([
  { id: 1, level: '高危', name: '张某某', desc: '血糖持续偏高' },
  { id: 2, level: '高危', name: '李某某', desc: '血压危急值' },
  { id: 3, level: '中危', name: '王某某', desc: '用药依从性差' },
  { id: 4, level: '高危', name: '赵某某', desc: '3天未监测' },
  { id: 5, level: '中危', name: '孙某某', desc: '血脂异常' },
])

// Mock geographic scatter data (simulating patient locations around Beijing)
const generateMockData = () => {
  const data: any[] = []
  const regions = [
    { name: '朝阳区', cx: 116.48, cy: 39.92, range: 0.06 },
    { name: '海淀区', cx: 116.30, cy: 39.96, range: 0.05 },
    { name: '丰台区', cx: 116.28, cy: 39.85, range: 0.05 },
    { name: '东城区', cx: 116.42, cy: 39.93, range: 0.02 },
    { name: '西城区', cx: 116.37, cy: 39.92, range: 0.02 },
    { name: '通州区', cx: 116.66, cy: 39.91, range: 0.06 },
    { name: '大兴区', cx: 116.34, cy: 39.73, range: 0.07 },
    { name: '昌平区', cx: 116.23, cy: 40.22, range: 0.06 },
    { name: '石景山区', cx: 116.22, cy: 39.91, range: 0.03 },
    { name: '顺义区', cx: 116.65, cy: 40.13, range: 0.06 },
  ]

  const risks = ['高危', '中危', '低危']
  const diseases = ['糖尿病', '高血压', '冠心病', '慢阻肺']

  for (const region of regions) {
    const count = 30 + Math.floor(Math.random() * 40)
    for (let i = 0; i < count; i++) {
      const risk = risks[Math.floor(Math.random() * 3)]
      const disease = diseases[Math.floor(Math.random() * 4)]
      data.push({
        name: `${region.name}-患者${i + 1}`,
        value: [
          region.cx + (Math.random() - 0.5) * region.range * 2,
          region.cy + (Math.random() - 0.5) * region.range * 2,
        ],
        risk,
        disease,
        region: region.name,
      })
    }
  }
  return data
}

const allData = ref(generateMockData())

// ---- Chart Rendering ----

const riskColorMap: Record<string, string> = {
  '高危': '#F56C6C',
  '中危': '#E6A23C',
  '低危': '#67C23A',
}

const riskSizeMap: Record<string, number> = {
  '高危': 14,
  '中危': 10,
  '低危': 7,
}

const renderChart = () => {
  if (!mapChartRef.value) return
  if (mapChart) mapChart.dispose()
  mapChart = echarts.init(mapChartRef.value)

  let filteredData = allData.value
  if (riskFilter.value) {
    filteredData = filteredData.filter(d => d.risk === riskFilter.value)
  }
  if (diseaseFilter.value) {
    filteredData = filteredData.filter(d => d.disease === diseaseFilter.value)
  }

  // Group data by risk level for separate series
  const seriesData: Record<string, any[]> = { '高危': [], '中危': [], '低危': [] }
  for (const item of filteredData) {
    if (seriesData[item.risk]) {
      seriesData[item.risk].push(item)
    }
  }

  const series = Object.entries(seriesData).map(([risk, data]) => ({
    name: risk,
    type: 'scatter',
    coordinateSystem: 'cartesian2d',
    data: data.map(d => ({
      value: d.value,
      name: d.name,
      itemStyle: { color: riskColorMap[risk] },
      _raw: d,
    })),
    symbolSize: riskSizeMap[risk],
    itemStyle: {
      color: riskColorMap[risk],
      opacity: 0.75,
    },
    emphasis: {
      itemStyle: {
        opacity: 1,
        borderColor: '#fff',
        borderWidth: 2,
      },
    },
  }))

  mapChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        const raw = params.data._raw
        return `<strong>${raw.region}</strong><br/>
                风险等级: <span style="color:${riskColorMap[raw.risk]}">${raw.risk}</span><br/>
                疾病: ${raw.disease}`
      },
    },
    grid: {
      left: '3%',
      right: '3%',
      top: '3%',
      bottom: '3%',
      containLabel: true,
    },
    xAxis: {
      type: 'value',
      name: '经度',
      min: 116.0,
      max: 116.9,
      axisLabel: { formatter: '{value}°E', fontSize: 11 },
      splitLine: { lineStyle: { type: 'dashed', color: '#eee' } },
    },
    yAxis: {
      type: 'value',
      name: '纬度',
      min: 39.6,
      max: 40.4,
      axisLabel: { formatter: '{value}°N', fontSize: 11 },
      splitLine: { lineStyle: { type: 'dashed', color: '#eee' } },
    },
    series,
  })
}

const handleResize = () => {
  mapChart?.resize()
}

watch([riskFilter, diseaseFilter], () => {
  renderChart()
})

onMounted(() => {
  renderChart()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  mapChart?.dispose()
})
</script>

<style scoped>
.risk-map-page {
  padding: 0;
}

.map-card {
  height: 100%;
}

.map-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.map-controls {
  display: flex;
  align-items: center;
}

.map-chart {
  width: 100%;
  height: 560px;
}

.map-legend {
  display: flex;
  justify-content: center;
  gap: 24px;
  margin-top: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #606266;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.stats-card :deep(.el-card__header) {
  padding: 12px 16px;
}

.stats-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.stat-item {
  margin-bottom: 16px;
}

.stat-item:last-child {
  margin-bottom: 0;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
}

.stat-item.danger .stat-value { color: #F56C6C; }
.stat-item.warning .stat-value { color: #E6A23C; }
.stat-item.success .stat-value { color: #67C23A; }

.stat-label {
  font-size: 13px;
  color: #909399;
  margin: 2px 0 6px;
}

.rank-item {
  display: flex;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f5f7fa;
}

.rank-item:last-child {
  border-bottom: none;
}

.rank-index {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: #909399;
  margin-right: 10px;
  flex-shrink: 0;
}

.rank-index.top {
  background: #F56C6C;
  color: #fff;
}

.rank-name {
  flex: 1;
  font-size: 14px;
  color: #303133;
}

.rank-value {
  font-size: 13px;
  color: #F56C6C;
  font-weight: 600;
}

.alert-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid #f5f7fa;
  font-size: 13px;
}

.alert-item:last-child {
  border-bottom: none;
}

.alert-name {
  color: #303133;
  font-weight: 500;
  white-space: nowrap;
}

.alert-desc {
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
