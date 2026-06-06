<template>
  <div class="knowledge-base-page">
    <!-- Summary Cards -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F97316, #FB923C);">
            <el-icon :size="28" color="#fff"><Document /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.totalArticles }}</div>
            <div class="summary-label">文章总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #67C23A, #85ce61);">
            <el-icon :size="28" color="#fff"><CircleCheck /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.publishedCount }}</div>
            <div class="summary-label">已发布</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #E6A23C, #ebb563);">
            <el-icon :size="28" color="#fff"><View /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.totalReads }}</div>
            <div class="summary-label">总阅读量</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="summary-icon" style="background: linear-gradient(135deg, #F56C6C, #f89898);">
            <el-icon :size="28" color="#fff"><TrendCharts /></el-icon>
          </div>
          <div class="summary-info">
            <div class="summary-value">{{ stats.weekNew }}</div>
            <div class="summary-label">本周新增</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Main Content: Left Tree + Right Grid -->
    <div class="main-content">
      <!-- Left Sidebar: Category Tree -->
      <el-card class="left-sidebar" shadow="never">
        <template #header>
          <div class="sidebar-header">
            <span>知识分类</span>
            <div>
              <el-button type="primary" link :icon="Plus" @click="handleAddCategory" />
              <el-button type="warning" link :icon="Edit" @click="handleEditCategory" :disabled="!selectedCategory" />
              <el-button type="danger" link :icon="Delete" @click="handleDeleteCategory" :disabled="!selectedCategory" />
            </div>
          </div>
        </template>
        <el-input v-model="categorySearch" placeholder="搜索分类" clearable :prefix-icon="Search" style="margin-bottom: 12px;" />
        <el-tree
          ref="categoryTreeRef"
          :data="filteredCategoryTree"
          :props="{ label: 'name', children: 'children' }"
          node-key="id"
          highlight-current
          default-expand-all
          @node-click="handleCategorySelect"
        >
          <template #default="{ node, data }">
            <span class="tree-node">
              <el-icon v-if="data.icon" style="margin-right: 6px;"><component :is="data.icon" /></el-icon>
              <span>{{ node.label }}</span>
              <el-badge :value="data.article_count || 0" type="info" class="tree-badge" />
            </span>
          </template>
        </el-tree>
      </el-card>

      <!-- Right Side: Articles -->
      <div class="right-content">
        <el-card shadow="never">
          <!-- Toolbar -->
          <div class="articles-toolbar">
            <el-input v-model="articleSearch" placeholder="搜索文章标题/关键词" clearable :prefix-icon="Search" style="width: 240px;" @keyup.enter="loadArticles" @clear="loadArticles" />
            <el-select v-model="diseaseFilter" placeholder="病种" clearable style="width: 130px; margin-left: 12px;" @change="loadArticles">
              <el-option label="糖尿病" value="diabetes" />
              <el-option label="高血压" value="hypertension" />
              <el-option label="合并" value="both" />
            </el-select>
            <el-select v-model="publishFilter" placeholder="发布状态" clearable style="width: 130px; margin-left: 12px;" @change="loadArticles">
              <el-option label="已发布" value="published" />
              <el-option label="草稿" value="draft" />
            </el-select>
            <div style="flex: 1;" />
            <el-button type="primary" :icon="Plus" @click="handleCreateArticle">新建文章</el-button>
          </div>

          <!-- Article Grid -->
          <el-row :gutter="16" v-loading="articlesLoading" style="margin-top: 16px;">
            <el-col :span="6" v-for="article in articles" :key="article.id" style="margin-bottom: 16px;">
              <el-card shadow="hover" class="article-card" :body-style="{ padding: 0 }">
                <div class="article-cover" :style="{ backgroundImage: article.cover_image ? `url(${article.cover_image})` : 'none' }">
                  <div v-if="!article.cover_image" class="cover-placeholder">
                    <el-icon :size="32" color="#c0c4cc"><Document /></el-icon>
                  </div>
                  <el-tag class="article-status-tag" size="small" :type="article.status === 'published' ? 'success' : 'info'" effect="dark">
                    {{ article.status === 'published' ? '已发布' : '草稿' }}
                  </el-tag>
                </div>
                <div class="article-body">
                  <h4 class="article-title" @click="handleEditArticle(article)">{{ article.title }}</h4>
                  <p class="article-summary">{{ article.summary || '暂无摘要' }}</p>
                  <div class="article-tags">
                    <el-tag v-for="tag in (article.tags || []).slice(0, 3)" :key="tag" size="small" type="info" effect="plain" style="margin-right: 4px;">{{ tag }}</el-tag>
                  </div>
                  <div class="article-footer">
                    <span class="read-count"><el-icon><View /></el-icon> {{ article.read_count || 0 }}</span>
                    <span class="article-date">{{ article.created_at?.slice(0, 10) }}</span>
                  </div>
                  <div class="article-actions">
                    <el-button type="primary" link size="small" @click="handleEditArticle(article)">编辑</el-button>
                    <el-button v-if="article.status === 'draft'" type="success" link size="small" @click="handlePublish(article)">发布</el-button>
                    <el-button v-if="article.status === 'published'" type="warning" link size="small" @click="handleUnpublish(article)">下架</el-button>
                    <el-button type="danger" link size="small" @click="handleDeleteArticle(article)">删除</el-button>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="24" v-if="articles.length === 0 && !articlesLoading">
              <el-empty description="暂无文章" />
            </el-col>
          </el-row>

          <!-- Pagination -->
          <div class="pagination-wrapper">
            <el-pagination background layout="total, sizes, prev, pager, next" :total="articleTotal" v-model:current-page="articlePage" v-model:page-size="articlePageSize" :page-sizes="[12, 24, 48]" @size-change="loadArticles" @current-change="loadArticles" />
          </div>
        </el-card>
      </div>
    </div>

    <!-- Category Dialog -->
    <el-dialog v-model="showCategoryDialog" :title="categoryForm.id ? '编辑分类' : '新建分类'" width="500px" destroy-on-close>
      <el-form :model="categoryForm" label-width="80px" :rules="categoryRules" ref="categoryFormRef">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="categoryForm.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="上级分类">
          <el-tree-select v-model="categoryForm.parent_id" :data="categoryTree" :props="{ label: 'name', value: 'id' }" placeholder="无上级" clearable check-strictly style="width: 100%;" />
        </el-form-item>
        <el-form-item label="排序号">
          <el-input-number v-model="categoryForm.sort_order" :min="0" :max="999" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="categoryForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCategoryDialog = false">取消</el-button>
        <el-button type="primary" @click="submitCategoryForm" :loading="categorySubmitting">确定</el-button>
      </template>
    </el-dialog>

    <!-- Article Dialog -->
    <el-drawer v-model="showArticleDialog" :title="articleForm.id ? '编辑文章' : '新建文章'" size="80%" destroy-on-close direction="rtl">
      <el-form :model="articleForm" label-width="90px" :rules="articleRules" ref="articleFormRef">
        <el-row :gutter="24">
          <el-col :span="12">
            <el-form-item label="文章标题" prop="title">
              <el-input v-model="articleForm.title" placeholder="请输入文章标题" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属分类" prop="category_id">
              <el-tree-select v-model="articleForm.category_id" :data="categoryTree" :props="{ label: 'name', value: 'id' }" placeholder="选择分类" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="内容类型">
              <el-select v-model="articleForm.content_type" style="width: 100%;">
                <el-option label="图文" value="rich_text" />
                <el-option label="视频" value="video" />
                <el-option label="音频" value="audio" />
                <el-option label="外部链接" value="link" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="适用病种">
              <el-select v-model="articleForm.disease_types" multiple style="width: 100%;" placeholder="选择适用病种">
                <el-option label="糖尿病" value="diabetes" />
                <el-option label="高血压" value="hypertension" />
                <el-option label="通用" value="general" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="封面图片">
              <el-input v-model="articleForm.cover_image" placeholder="封面图片URL" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="标签">
              <el-select v-model="articleForm.tags" multiple filterable allow-create default-first-option style="width: 100%;" placeholder="输入标签后回车">
                <el-option v-for="t in commonTags" :key="t" :label="t" :value="t" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="摘要">
              <el-input v-model="articleForm.summary" type="textarea" :rows="2" placeholder="文章摘要" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="正文内容" prop="content">
              <el-input v-model="articleForm.content" type="textarea" :rows="16" placeholder="请输入文章HTML内容" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="showArticleDialog = false">取消</el-button>
        <el-button @click="submitArticle('draft')" :loading="articleSubmitting">保存草稿</el-button>
        <el-button type="primary" @click="submitArticle('published')" :loading="articleSubmitting">发布</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Document, CircleCheck, View, TrendCharts, Plus, Edit, Delete, Search } from '@element-plus/icons-vue'
import axios from 'axios'

import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

const http = axios.create({ baseURL: '', timeout: 30000 })
http.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ---- State ----
const stats = reactive({ totalArticles: 0, publishedCount: 0, totalReads: 0, weekNew: 0 })
const categoryTree = ref<any[]>([])
const selectedCategory = ref<any>(null)
const categorySearch = ref('')
const categoryTreeRef = ref()

// Articles
const articles = ref<any[]>([])
const articlesLoading = ref(false)
const articleSearch = ref('')
const diseaseFilter = ref('')
const publishFilter = ref('')
const articlePage = ref(1)
const articlePageSize = ref(12)
const articleTotal = ref(0)
const commonTags = ref(['糖尿病', '高血压', '饮食', '运动', '用药', '并发症', '自我监测', '心理', '生活方式'])

// Category dialog
const showCategoryDialog = ref(false)
const categoryForm = reactive({ id: null as number | null, name: '', parent_id: null as number | null, sort_order: 0, description: '' })
const categoryFormRef = ref<FormInstance>()
const categorySubmitting = ref(false)
const categoryRules: FormRules = { name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }] }

// Article dialog
const showArticleDialog = ref(false)
const articleForm = reactive({
  id: null as number | null, title: '', category_id: null as number | null, content_type: 'rich_text',
  summary: '', tags: [] as string[], disease_types: [] as string[], cover_image: '', content: '', status: 'draft'
})
const articleFormRef = ref<FormInstance>()
const articleSubmitting = ref(false)
const articleRules: FormRules = {
  title: [{ required: true, message: '请输入文章标题', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  content: [{ required: true, message: '请输入文章内容', trigger: 'blur' }]
}

// ---- Computed ----
const filteredCategoryTree = computed(() => {
  if (!categorySearch.value) return categoryTree.value
  const kw = categorySearch.value.toLowerCase()
  const filter = (nodes: any[]): any[] => nodes.filter(n => n.name.toLowerCase().includes(kw) || (n.children && filter(n.children).length > 0))
    .map(n => ({ ...n, children: n.children ? filter(n.children) : [] }))
  return filter(categoryTree.value)
})

// ---- API calls ----
async function loadStats() {
  try { const { data } = await http.get('/api/knowledge/stats'); Object.assign(stats, data) }
  catch { /* use defaults */ }
}

async function loadCategoryTree() {
  try {
    const { data } = await http.get('/api/knowledge/categories')
    const cats = data?.data || data
    categoryTree.value = Array.isArray(cats) ? cats : []
  } catch { categoryTree.value = [] }
}

async function loadArticles() {
  articlesLoading.value = true
  try {
    const params: any = { page: articlePage.value, page_size: articlePageSize.value }
    if (selectedCategory.value) params.category_id = selectedCategory.value.id
    if (articleSearch.value) params.keyword = articleSearch.value
    if (diseaseFilter.value) params.disease_type = diseaseFilter.value
    if (publishFilter.value) params.status = publishFilter.value
    const { data } = await http.get('/api/knowledge/articles', { params })
    const result = data?.data || data
    articles.value = Array.isArray(result) ? result : (result?.items || [])
    articleTotal.value = data?.total || articles.value.length
  } catch { articles.value = [] }
  finally { articlesLoading.value = false }
}

// ---- Category handlers ----
function handleCategorySelect(node: any) { selectedCategory.value = node; articlePage.value = 1; loadArticles() }
function handleAddCategory() { Object.assign(categoryForm, { id: null, name: '', parent_id: selectedCategory.value?.id || null, sort_order: 0, description: '' }); showCategoryDialog.value = true }
function handleEditCategory() {
  if (!selectedCategory.value) return
  Object.assign(categoryForm, { id: selectedCategory.value.id, name: selectedCategory.value.name, parent_id: selectedCategory.value.parent_id || null, sort_order: selectedCategory.value.sort_order || 0, description: selectedCategory.value.description || '' })
  showCategoryDialog.value = true
}
async function handleDeleteCategory() {
  if (!selectedCategory.value) return
  await ElMessageBox.confirm(`确定删除分类"${selectedCategory.value.name}"及其所有子分类？`, '提示', { type: 'warning' })
  try { await http.delete(`/api/knowledge/categories/${selectedCategory.value.id}`); ElMessage.success('删除成功'); selectedCategory.value = null; loadCategoryTree(); loadArticles(); loadStats() }
  catch { ElMessage.error('删除失败') }
}
async function submitCategoryForm() {
  await categoryFormRef.value?.validate()
  categorySubmitting.value = true
  try {
    if (categoryForm.id) { await http.put(`/api/knowledge/categories/${categoryForm.id}`, categoryForm) }
    else { await http.post('/api/knowledge/categories', categoryForm) }
    ElMessage.success(categoryForm.id ? '修改成功' : '创建成功'); showCategoryDialog.value = false; loadCategoryTree(); loadStats()
  } catch { ElMessage.error('操作失败') }
  finally { categorySubmitting.value = false }
}

// ---- Article handlers ----
function handleCreateArticle() {
  Object.assign(articleForm, { id: null, title: '', category_id: selectedCategory.value?.id || null, content_type: 'rich_text', summary: '', tags: [], disease_types: [], cover_image: '', content: '', status: 'draft' })
  showArticleDialog.value = true
}
function handleEditArticle(article: any) {
  Object.assign(articleForm, {
    id: article.id, title: article.title, category_id: article.category_id, content_type: article.content_type || 'rich_text',
    summary: article.summary || '', tags: article.tags || [], disease_types: article.disease_types || [], cover_image: article.cover_image || '', content: article.content || '', status: article.status
  })
  showArticleDialog.value = true
}
async function handlePublish(article: any) {
  try { await http.put(`/api/knowledge/articles/${article.id}`, { status: 'published' }); ElMessage.success('已发布'); loadArticles(); loadStats() }
  catch { ElMessage.error('发布失败') }
}
async function handleUnpublish(article: any) {
  try { await http.put(`/api/knowledge/articles/${article.id}`, { status: 'draft' }); ElMessage.success('已下架'); loadArticles(); loadStats() }
  catch { ElMessage.error('操作失败') }
}
async function handleDeleteArticle(article: any) {
  await ElMessageBox.confirm(`确定删除文章"${article.title}"？`, '提示', { type: 'warning' })
  try { await http.delete(`/api/knowledge/articles/${article.id}`); ElMessage.success('已删除'); loadArticles(); loadStats() }
  catch { ElMessage.error('删除失败') }
}
async function submitArticle(status: string) {
  await articleFormRef.value?.validate()
  articleSubmitting.value = true
  const payload = { ...articleForm, status }
  try {
    if (articleForm.id) { await http.put(`/api/knowledge/articles/${articleForm.id}`, payload) }
    else { await http.post('/api/knowledge/articles', payload) }
    ElMessage.success(status === 'published' ? '发布成功' : '保存成功'); showArticleDialog.value = false; loadArticles(); loadStats()
  } catch { ElMessage.error('操作失败') }
  finally { articleSubmitting.value = false }
}

// ---- Auto filter ----
let pendingAction = ''
const { applied: kbApplied } = useRouteAutoFilter({
  keyword: (v) => { articleSearch.value = v },
  disease_type: (v) => { diseaseFilter.value = v },
  action: (v) => { pendingAction = v },
}, {
  onApplied: () => loadArticles(),
})

// ---- Init ----
onMounted(() => {
  loadCategoryTree()
  if (!kbApplied.value) loadArticles()
  loadStats()
  if (pendingAction === 'create') { handleCreateArticle(); pendingAction = '' }
})
</script>

<style scoped>
.knowledge-base-page { padding: 0; }
.summary-row { margin-bottom: 20px; }
.summary-card { display: flex; align-items: center; padding: 20px; }
.summary-card :deep(.el-card__body) { display: flex; align-items: center; width: 100%; }
.summary-icon { width: 56px; height: 56px; border-radius: 12px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.summary-info { margin-left: 16px; }
.summary-value { font-size: 28px; font-weight: 700; color: #303133; line-height: 1.2; }
.summary-label { font-size: 13px; color: #909399; margin-top: 4px; }
.main-content { display: flex; gap: 20px; }
.left-sidebar { width: 280px; flex-shrink: 0; }
.sidebar-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.right-content { flex: 1; min-width: 0; }
.tree-node { display: flex; align-items: center; justify-content: space-between; width: 100%; padding-right: 8px; }
.tree-badge { margin-left: 8px; }
.articles-toolbar { display: flex; align-items: center; }
.article-card { cursor: default; transition: all .2s; overflow: hidden; }
.article-card:hover { transform: translateY(-3px); box-shadow: 0 6px 20px rgba(0, 0, 0, 0.1); }
.article-cover { height: 140px; background: linear-gradient(135deg, #e8f0fe, #f0f5ff); background-size: cover; background-position: center; position: relative; display: flex; align-items: center; justify-content: center; }
.cover-placeholder { display: flex; align-items: center; justify-content: center; width: 100%; height: 100%; }
.article-status-tag { position: absolute; top: 8px; right: 8px; }
.article-body { padding: 14px; }
.article-title { font-size: 14px; font-weight: 600; color: #303133; margin: 0 0 6px 0; cursor: pointer; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.article-title:hover { color: #F97316; }
.article-summary { font-size: 12px; color: #909399; margin: 0 0 8px 0; line-height: 1.4; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; min-height: 34px; }
.article-tags { margin-bottom: 8px; min-height: 22px; }
.article-footer { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: #909399; margin-bottom: 8px; }
.read-count { display: flex; align-items: center; gap: 4px; }
.article-date { font-size: 11px; }
.article-actions { display: flex; gap: 4px; border-top: 1px solid #f0f0f0; padding-top: 8px; }
.pagination-wrapper { display: flex; justify-content: flex-end; margin-top: 16px; }
</style>
