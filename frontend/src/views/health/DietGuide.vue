<template>
  <div class="diet-guide">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">饮食指导</span>
        </div>
      </template>

      <!-- 统计卡片 -->
      <el-row :gutter="16">
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#F97316"><Document /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.todayPlans }}</div>
                <div class="stat-label">膳食方案总数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#67c23a"><CircleCheck /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.nutritionRate }}%</div>
                <div class="stat-label">营养达标率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#e6a23c"><Bell /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.pendingGuide }}</div>
                <div class="stat-label">待调整人数</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6" :xs="12">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <el-icon :size="32" color="#9b59b6"><Refresh /></el-icon>
              <div class="stat-info">
                <div class="stat-value">{{ summaryStats.updatedPlans }}</div>
                <div class="stat-label">执行中方案</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 内容 Tabs -->
      <el-tabs v-model="activeTab" style="margin-top: 20px">
        <!-- 膳食方案 Tab -->
        <el-tab-pane label="膳食方案" name="plans">
          <el-table :data="dietPlans" stripe style="width: 100%" v-loading="plansLoading">
            <el-table-column prop="patientName" label="患者" min-width="100" />
            <el-table-column label="方案类型" min-width="120">
              <template #default="{ row }">
                <el-tag :type="planTypeTag(row.planType)" size="small">{{ row.planType }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="calorieTarget" label="热量目标(kcal)" min-width="130" />
            <el-table-column label="碳水比例" min-width="90">
              <template #default="{ row }">{{ row.carbRatio }}%</template>
            </el-table-column>
            <el-table-column label="蛋白比例" min-width="90">
              <template #default="{ row }">{{ row.proteinRatio }}%</template>
            </el-table-column>
            <el-table-column label="脂肪比例" min-width="90">
              <template #default="{ row }">{{ row.fatRatio }}%</template>
            </el-table-column>
            <el-table-column label="状态" min-width="90">
              <template #default="{ row }">
                <el-tag :type="planStatusTag(row.status)" size="small">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="updateDate" label="更新日期" min-width="110" />
          </el-table>
        </el-tab-pane>

        <!-- 营养分析 Tab -->
        <el-tab-pane label="营养分析" name="analysis">
          <el-row :gutter="20">
            <el-col :span="12">
              <el-card shadow="hover">
                <template #header><span>人群营养达标概况</span></template>
                <div class="nutrition-analysis">
                  <div v-for="item in nutritionOverview" :key="item.label" class="nutrition-row">
                    <span class="nutrition-label">{{ item.label }}</span>
                    <el-progress :percentage="item.rate" :color="item.color" :stroke-width="16" :text-inside="true" />
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <el-card shadow="hover">
                <template #header><span>常见营养问题</span></template>
                <div class="issue-list">
                  <div v-for="issue in nutritionIssues" :key="issue.title" class="issue-item">
                    <div class="issue-header">
                      <el-tag :type="issue.severity" size="small" effect="dark">{{ issue.level }}</el-tag>
                      <span class="issue-title">{{ issue.title }}</span>
                    </div>
                    <p class="issue-desc">{{ issue.description }}</p>
                    <div class="issue-meta"><span>涉及人数: {{ issue.affectedCount }}人</span></div>
                  </div>
                </div>
              </el-card>
            </el-col>
          </el-row>

          <el-card shadow="hover" style="margin-top: 20px">
            <template #header><span>各类人群每日营养摄入参考</span></template>
            <el-table :data="nutritionReference" stripe>
              <el-table-column prop="group" label="人群类型" width="140" />
              <el-table-column prop="calories" label="热量(kcal)" width="120" />
              <el-table-column prop="carbs" label="碳水(g)" width="100" />
              <el-table-column prop="protein" label="蛋白质(g)" width="100" />
              <el-table-column prop="fat" label="脂肪(g)" width="100" />
              <el-table-column prop="fiber" label="膳食纤维(g)" width="120" />
              <el-table-column prop="sodium" label="钠(mg)" width="100" />
              <el-table-column prop="note" label="备注" min-width="160" show-overflow-tooltip />
            </el-table>
          </el-card>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { Document, CircleCheck, Bell, Refresh } from '@element-plus/icons-vue'
import { dietPlanAPI } from '@/api'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const activeTab = ref('plans')

useRouteAutoFilter({
  tab: (v) => { activeTab.value = v },
})
const plansLoading = ref(false)

const summaryStats = ref({ todayPlans: 0, nutritionRate: 0, pendingGuide: 0, updatedPlans: 0 })
const dietPlans = ref<any[]>([])

// 营养分析和参考数据（静态参考标准）
const nutritionOverview = [
  { label: '热量达标', rate: 72, color: '#67c23a' },
  { label: '蛋白质达标', rate: 68, color: '#F97316' },
  { label: '碳水化合物达标', rate: 75, color: '#e6a23c' },
  { label: '脂肪控制达标', rate: 60, color: '#f56c6c' },
  { label: '膳食纤维达标', rate: 45, color: '#909399' },
  { label: '钠摄入控制达标', rate: 55, color: '#eb6ea5' },
]

const nutritionIssues = [
  { title: '碳水化合物摄入过高', level: '警告', severity: 'warning' as const, description: '部分糖尿病患者碳水化合物占比超过推荐值，需加强膳食指导', affectedCount: 12 },
  { title: '蛋白质摄入不足', level: '注意', severity: 'info' as const, description: '老年人群蛋白质摄入偏低，可能影响肌肉维持和免疫功能', affectedCount: 8 },
  { title: '钠摄入超标', level: '严重', severity: 'danger' as const, description: '高血压患者中仍有较多人日均钠摄入超过2000mg', affectedCount: 15 },
  { title: '膳食纤维不足', level: '注意', severity: 'info' as const, description: '整体人群膳食纤维摄入不足，建议增加全谷物和蔬菜比例', affectedCount: 22 },
]

const nutritionReference = [
  { group: '糖尿病患者', calories: '1600-1800', carbs: '200-240', protein: '70-85', fat: '50-60', fiber: '25-30', sodium: '<2000', note: '低GI食物为主，分餐进食' },
  { group: '高血压患者', calories: '1600-2000', carbs: '230-280', protein: '65-80', fat: '45-60', fiber: '25-30', sodium: '<1500', note: '严格限盐，多食富钾蔬果' },
  { group: '老年人(65+)', calories: '1500-1800', carbs: '210-250', protein: '75-90', fat: '45-55', fiber: '20-25', sodium: '<2000', note: '高蛋白质，易消化食物为主' },
  { group: '孕产妇', calories: '2000-2300', carbs: '280-320', protein: '80-100', fat: '55-70', fiber: '25-30', sodium: '<2300', note: '补充叶酸、铁、钙，营养均衡' },
  { group: '肥胖减重', calories: '1400-1600', carbs: '170-220', protein: '80-95', fat: '40-50', fiber: '30-35', sodium: '<2000', note: '高蛋白低热量，增加饱腹感' },
]

const planTypeTag = (t: string): any => ({ '糖尿病膳食': 'warning', '高血压膳食': 'danger', '低盐低脂膳食': 'primary', '孕期营养膳食': 'success', '均衡膳食': 'primary', '减重膳食': 'info', '老年营养膳食': 'info' }[t] || 'info')
const planStatusTag = (s: string): any => ({ '执行中': 'success', '待调整': 'warning', '已暂停': 'danger', '已完成': 'info' }[s] || 'info')

onMounted(async () => {
  try {
    const res: any = await dietPlanAPI.summary()
    summaryStats.value = res.data
  } catch (e) {}

  plansLoading.value = true
  try {
    const res: any = await dietPlanAPI.list()
    dietPlans.value = res.data || []
  } finally {
    plansLoading.value = false
  }
})
</script>

<style scoped>
.diet-guide { padding: 0; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.page-title { font-size: 18px; font-weight: 600; color: #303133; }
.stat-card { height: 100px; transition: all 0.3s; }
.stat-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1); }
.stat-content { display: flex; align-items: center; gap: 16px; height: 100%; }
.stat-info { flex: 1; }
.stat-value { font-size: 26px; font-weight: bold; color: #303133; }
.stat-label { font-size: 13px; color: #909399; margin-top: 2px; }
.nutrition-analysis { display: flex; flex-direction: column; gap: 16px; }
.nutrition-row { display: flex; align-items: center; gap: 12px; }
.nutrition-label { width: 110px; text-align: right; font-size: 13px; font-weight: 500; color: #606266; flex-shrink: 0; }
.nutrition-row .el-progress { flex: 1; }
.issue-list { display: flex; flex-direction: column; gap: 16px; }
.issue-item { padding: 12px; background: #f5f7fa; border-radius: 6px; }
.issue-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.issue-title { font-weight: 600; color: #303133; font-size: 14px; }
.issue-desc { color: #606266; font-size: 13px; margin: 0 0 6px 0; line-height: 1.6; }
.issue-meta { color: #909399; font-size: 12px; }
</style>
