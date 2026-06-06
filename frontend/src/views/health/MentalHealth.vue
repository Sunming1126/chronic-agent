<template>
  <div class="mental-health-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <span class="page-title">心理健康指导</span>
          <el-button type="primary" @click="showNewAssessment = true">新建评估</el-button>
        </div>
      </template>

      <el-tabs v-model="activeTab" @tab-change="handleTabChange">
        <!-- 心理评估 Tab -->
        <el-tab-pane label="心理评估" name="assessment">
          <el-table :data="assessmentList" stripe style="width: 100%" v-loading="assessLoading">
            <el-table-column prop="name" label="量表名称" min-width="180" />
            <el-table-column prop="type" label="评估类型" width="120">
              <template #default="{ row }">
                <el-tag size="small" :type="assessTypeTag(row.type)">{{ row.type }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="questionCount" label="题目数" width="80" align="center" />
            <el-table-column label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="row.status === '已完成' ? 'success' : 'warning'" size="small">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="得分" width="100" align="center">
              <template #default="{ row }">
                <span v-if="row.score !== null" :style="{ color: scoreColor(row.score, row.maxScore), fontWeight: 'bold' }">
                  {{ row.score }} / {{ row.maxScore }}
                </span>
                <span v-else style="color: #c0c4cc;">--</span>
              </template>
            </el-table-column>
            <el-table-column label="风险等级" width="100" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.riskLevel" :type="riskTag(row.riskLevel)" size="small">{{ row.riskLevel }}</el-tag>
                <span v-else style="color: #c0c4cc;">--</span>
              </template>
            </el-table-column>
            <el-table-column prop="completedAt" label="完成时间" width="160" />
          </el-table>
        </el-tab-pane>

        <!-- 文章资源 Tab -->
        <el-tab-pane label="文章资源" name="articles">
          <div class="filter-bar">
            <el-radio-group v-model="articleCategory" size="small" @change="loadArticles">
              <el-radio-button label="">全部</el-radio-button>
              <el-radio-button label="焦虑管理">焦虑管理</el-radio-button>
              <el-radio-button label="情绪调节">情绪调节</el-radio-button>
              <el-radio-button label="睡眠改善">睡眠改善</el-radio-button>
              <el-radio-button label="压力应对">压力应对</el-radio-button>
              <el-radio-button label="正念冥想">正念冥想</el-radio-button>
            </el-radio-group>
          </div>
          <el-row :gutter="20" style="margin-top: 16px;">
            <el-col :span="8" v-for="article in articles" :key="article.id">
              <el-card shadow="hover" class="article-card" @click="handleViewArticle(article)">
                <div class="article-cover" :style="{ background: article.coverColor || 'linear-gradient(135deg, #667eea, #764ba2)' }">
                  <el-icon :size="32" color="#fff"><Reading /></el-icon>
                </div>
                <div class="article-info">
                  <el-tag size="small" :type="articleTagType(article.category)">{{ article.category }}</el-tag>
                  <h4 class="article-title">{{ article.title }}</h4>
                  <p class="article-desc">{{ article.summary }}</p>
                  <div class="article-meta">
                    <span>{{ article.author }}</span>
                    <span>{{ article.readCount }} 阅读</span>
                  </div>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 干预记录 Tab -->
        <el-tab-pane label="干预记录" name="interventions">
          <el-timeline>
            <el-timeline-item
              v-for="item in interventionRecords"
              :key="item.id"
              :timestamp="item.time"
              :type="interventionType(item.level)"
              :hollow="item.level === '一般'"
              placement="top"
            >
              <el-card shadow="hover" class="intervention-card">
                <div class="intervention-header">
                  <span class="intervention-title">{{ item.title }}</span>
                  <el-tag size="small" :type="interventionType(item.level)">{{ item.level }}</el-tag>
                </div>
                <p class="intervention-content">{{ item.content }}</p>
                <div class="intervention-footer">
                  <span>干预方式: {{ item.method }}</span>
                  <span>执行人: {{ item.operator }}</span>
                  <el-tag v-if="item.followUp" size="small" type="info">需复评</el-tag>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-if="interventionRecords.length === 0" description="暂无干预记录" />
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 查看文章对话框 -->
    <el-drawer v-model="articleDialogVisible" :title="currentArticle?.title || '文章详情'" size="650px" direction="rtl">
      <div v-if="currentArticle" class="article-detail">
        <div class="article-detail-meta">
          <el-tag size="small">{{ currentArticle.category }}</el-tag>
          <span>作者: {{ currentArticle.author }}</span>
          <span>{{ currentArticle.publishDate }}</span>
        </div>
        <div class="article-detail-body">{{ currentArticle.content }}</div>
      </div>
    </el-drawer>

    <!-- 新建评估对话框 -->
    <el-dialog v-model="showNewAssessment" title="选择评估量表" width="500px">
      <el-form label-width="80px">
        <el-form-item label="量表">
          <el-select v-model="selectedScale" style="width: 100%;" placeholder="请选择评估量表">
            <el-option label="PHQ-9 抑郁症筛查" value="PHQ-9 抑郁症筛查量表" />
            <el-option label="GAD-7 焦虑障碍筛查" value="GAD-7 广泛性焦虑障碍量表" />
            <el-option label="PSS-10 压力感知量表" value="PSS-10 压力感知量表" />
            <el-option label="PSQI 睡眠质量指数" value="PSQI 匹兹堡睡眠质量指数" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showNewAssessment = false">取消</el-button>
        <el-button type="primary" @click="handleCreateAssessment">开始评估</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Reading } from '@element-plus/icons-vue'
import { mentalHealthAPI } from '@/api'

const activeTab = ref('assessment')
const articleCategory = ref('')
const articleDialogVisible = ref(false)
const currentArticle = ref<any>(null)
const showNewAssessment = ref(false)
const selectedScale = ref('')
const assessLoading = ref(false)

const assessmentList = ref<any[]>([])
const articles = ref<any[]>([])
const interventionRecords = ref<any[]>([])

const assessTypeTag = (t: string) => ({ '抑郁评估': 'danger', '焦虑评估': 'warning', '压力评估': 'primary', '睡眠评估': 'success' }[t] || 'info') as any
const scoreColor = (score: number, maxScore: number) => {
  const ratio = score / maxScore
  if (ratio >= 0.6) return '#F56C6C'
  if (ratio >= 0.4) return '#E6A23C'
  return '#67C23A'
}
const riskTag = (l: string) => ({ '轻度': 'success', '中度': 'warning', '重度': 'danger' }[l] || 'info') as any
const articleTagType = (c: string) => ({ '焦虑管理': 'warning', '情绪调节': 'primary', '睡眠改善': 'success', '压力应对': 'danger', '正念冥想': 'info' }[c] || 'info') as any
const interventionType = (l: string) => ({ '紧急': 'danger', '重要': 'warning', '一般': 'info' }[l] || 'info') as any

const loadAssessments = async () => {
  assessLoading.value = true
  try {
    const res: any = await mentalHealthAPI.assessments()
    assessmentList.value = res.data || []
  } finally {
    assessLoading.value = false
  }
}

const loadArticles = async () => {
  try {
    const res: any = await mentalHealthAPI.articles(articleCategory.value || undefined)
    articles.value = res.data || []
  } catch (e) {}
}

const loadInterventions = async () => {
  try {
    const res: any = await mentalHealthAPI.interventions()
    interventionRecords.value = res.data || []
  } catch (e) {}
}

const handleTabChange = (tab: string) => {
  if (tab === 'articles' && articles.value.length === 0) loadArticles()
  if (tab === 'interventions' && interventionRecords.value.length === 0) loadInterventions()
}

const handleViewArticle = async (article: any) => {
  currentArticle.value = article
  articleDialogVisible.value = true
  try { await mentalHealthAPI.markArticleRead(article.id) } catch (e) {}
}

const handleCreateAssessment = async () => {
  if (!selectedScale.value) {
    ElMessage.warning('请选择评估量表')
    return
  }
  const typeMap: Record<string, string> = {
    'PHQ-9': '抑郁评估', 'GAD-7': '焦虑评估', 'PSS-10': '压力评估', 'PSQI': '睡眠评估',
  }
  const key = selectedScale.value.split(' ')[0]
  try {
    await mentalHealthAPI.createAssessment({
      name: selectedScale.value,
      type: typeMap[key] || '综合评估',
    })
    ElMessage.success('评估任务已创建')
    showNewAssessment.value = false
    selectedScale.value = ''
    loadAssessments()
  } catch (e) {
    ElMessage.error('创建失败')
  }
}

onMounted(() => {
  loadAssessments()
})
</script>

<style scoped>
.mental-health-page { padding: 0; }
.page-header { display: flex; justify-content: space-between; align-items: center; }
.page-title { font-size: 18px; font-weight: 600; color: #303133; }
.filter-bar { padding: 4px 0; }
.article-card { margin-bottom: 20px; cursor: pointer; transition: transform 0.2s; }
.article-card:hover { transform: translateY(-4px); }
.article-cover { height: 120px; border-radius: 8px; display: flex; align-items: center; justify-content: center; margin-bottom: 12px; }
.article-info .article-title { margin: 8px 0 4px; font-size: 15px; color: #303133; line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.article-info .article-desc { font-size: 13px; color: #909399; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin: 4px 0; }
.article-meta { display: flex; justify-content: space-between; font-size: 12px; color: #c0c4cc; margin-top: 8px; }
.intervention-card { margin-bottom: 0; }
.intervention-header { display: flex; justify-content: space-between; align-items: center; }
.intervention-title { font-size: 15px; font-weight: 600; color: #303133; }
.intervention-content { font-size: 14px; color: #606266; line-height: 1.6; margin: 8px 0; }
.intervention-footer { display: flex; gap: 16px; font-size: 13px; color: #909399; align-items: center; }
.article-detail-meta { display: flex; align-items: center; gap: 16px; font-size: 13px; color: #909399; margin-bottom: 16px; }
.article-detail-body { font-size: 15px; color: #303133; line-height: 1.8; white-space: pre-line; }
</style>
