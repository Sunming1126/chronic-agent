<template>
  <div class="disease-edu-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <span class="page-title">疾病宣教库</span>
          <div>
            <el-input v-model="searchKeyword" placeholder="搜索标题或关键词" clearable style="width: 240px; margin-right: 12px;" :prefix-icon="Search" @keyup.enter="loadArticles" @clear="loadArticles" />
            <el-button @click="showCategoryDialog = true" style="margin-right: 8px;">新增分类</el-button>
            <el-button type="primary" @click="handleAddArticle">新增宣教</el-button>
          </div>
        </div>
      </template>

      <el-row :gutter="20">
        <!-- Left: Category Tree -->
        <el-col :span="6">
          <div class="tree-wrapper">
            <div class="tree-title">疾病分类</div>
            <el-tree
              :data="categoryTree"
              :props="{ label: 'name', children: 'children' }"
              node-key="id"
              default-expand-all
              highlight-current
              @node-click="handleNodeClick"
              v-loading="treeLoading"
            >
              <template #default="{ node, data }">
                <span class="tree-node">
                  <span>{{ node.label }}</span>
                  <el-badge v-if="data.article_count" :value="data.article_count" type="info" class="tree-badge" />
                </span>
              </template>
            </el-tree>
          </div>
        </el-col>

        <!-- Right: Article List -->
        <el-col :span="18">
          <div class="content-area">
            <div class="content-header">
              <span class="current-category">{{ selectedCategoryName || '全部分类' }}</span>
              <span class="article-count">共 {{ articles.length }} 条</span>
            </div>
            <el-table :data="articles" stripe style="width: 100%;" v-loading="listLoading">
              <el-table-column prop="title" label="标题" min-width="220">
                <template #default="{ row }">
                  <el-link type="primary" @click="handlePreview(row)">{{ row.title }}</el-link>
                </template>
              </el-table-column>
              <el-table-column label="疾病分类" width="120">
                <template #default="{ row }">
                  {{ row.category_name || '-' }}
                </template>
              </el-table-column>
              <el-table-column label="内容类型" width="100" align="center">
                <template #default="{ row }">
                  <el-tag size="small" :type="contentTypeTag(row.content_type)">{{ contentTypeLabel(row.content_type) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="read_count" label="阅读量" width="90" align="center" sortable />
              <el-table-column label="更新时间" width="160" sortable>
                <template #default="{ row }">
                  {{ row.updated_at || row.created_at || '-' }}
                </template>
              </el-table-column>
              <el-table-column label="操作" width="180" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" link size="small" @click="handlePreview(row)">预览</el-button>
                  <el-button type="warning" link size="small" @click="handleEditArticle(row)">编辑</el-button>
                  <el-button type="success" link size="small" @click="handlePublish(row)">{{ row.is_published ? '已发布' : '发布' }}</el-button>
                  <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- Preview Drawer -->
    <el-drawer v-model="previewVisible" :title="previewArticle?.title || '文章预览'" size="700px" direction="rtl">
      <div v-if="previewArticle" class="preview-content">
        <div class="preview-meta">
          <el-tag size="small">{{ previewArticle.category_name || '-' }}</el-tag>
          <el-tag size="small" :type="contentTypeTag(previewArticle.content_type)">{{ contentTypeLabel(previewArticle.content_type) }}</el-tag>
          <span>作者: {{ previewArticle.created_by || '-' }}</span>
          <span>阅读量: {{ previewArticle.read_count || 0 }}</span>
        </div>
        <el-divider />
        <div v-if="previewArticle.summary" style="color:#606266;font-size:14px;margin-bottom:12px;padding:8px 12px;background:#f5f7fa;border-radius:6px">
          {{ previewArticle.summary }}
        </div>
        <div class="preview-body" v-html="previewArticle.content"></div>
      </div>
    </el-drawer>

    <!-- Add/Edit Category Dialog -->
    <el-dialog v-model="showCategoryDialog" title="新增疾病分类" width="450px" destroy-on-close>
      <el-form :model="categoryForm" label-width="80px">
        <el-form-item label="分类名称" required>
          <el-input v-model="categoryForm.name" placeholder="如：糖尿病、高血压" />
        </el-form-item>
        <el-form-item label="上级分类">
          <el-select v-model="categoryForm.parent_id" placeholder="无（顶级分类）" clearable style="width: 100%;">
            <el-option v-for="cat in flatCategories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="categoryForm.sort_order" :min="0" :max="999" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCategoryDialog = false">取消</el-button>
        <el-button type="primary" :loading="categorySubmitting" @click="submitCategory">确定</el-button>
      </template>
    </el-dialog>

    <!-- Add/Edit Article Dialog -->
    <el-dialog v-model="showArticleDialog" :title="articleForm.id ? '编辑宣教' : '新增宣教'" width="700px" destroy-on-close>
      <el-form :model="articleForm" label-width="90px">
        <el-form-item label="标题" required>
          <el-input v-model="articleForm.title" placeholder="宣教文章标题" />
        </el-form-item>
        <el-form-item label="疾病分类" required>
          <el-select v-model="articleForm.category_id" placeholder="选择疾病分类" style="width: 100%;">
            <el-option v-for="cat in flatCategories" :key="cat.id" :label="cat.name" :value="cat.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="内容类型">
          <el-radio-group v-model="articleForm.content_type">
            <el-radio value="article">图文</el-radio>
            <el-radio value="video">视频</el-radio>
            <el-radio value="audio">音频</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="摘要">
          <el-input v-model="articleForm.summary" type="textarea" :rows="2" placeholder="简要描述" />
        </el-form-item>
        <el-form-item label="正文内容" required>
          <el-input v-model="articleForm.content" type="textarea" :rows="8" placeholder="宣教正文（支持HTML）" />
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="articleForm.tags_text" placeholder="多个标签用逗号分隔" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showArticleDialog = false">取消</el-button>
        <el-button type="primary" :loading="articleSubmitting" @click="submitArticle">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { knowledgeAPI } from '@/api/index'

const searchKeyword = ref('')
const selectedCategoryId = ref<number | null>(null)
const selectedCategoryName = ref('')
const previewVisible = ref(false)
const previewArticle = ref<any>(null)
const treeLoading = ref(false)
const listLoading = ref(false)

const categoryTree = ref<any[]>([])
const allCategories = ref<any[]>([])
const articles = ref<any[]>([])

// Category dialog
const showCategoryDialog = ref(false)
const categorySubmitting = ref(false)
const categoryForm = ref<any>({ name: '', parent_id: null, sort_order: 0 })

// Article dialog
const showArticleDialog = ref(false)
const articleSubmitting = ref(false)
const articleForm = ref<any>({ id: null, title: '', category_id: null, content_type: 'article', summary: '', content: '', tags_text: '' })

const flatCategories = computed(() => allCategories.value.filter(c => c.id !== 0))

const contentTypeTag = (type: string) => {
  const map: Record<string, string> = { article: 'primary', video: 'success', audio: 'warning', image: 'info' }
  return map[type] || 'info'
}

const contentTypeLabel = (type: string) => {
  const map: Record<string, string> = { article: '图文', video: '视频', audio: '音频', image: '图片' }
  return map[type] || type || '图文'
}

const loadCategories = async () => {
  treeLoading.value = true
  try {
    const res: any = await knowledgeAPI.listCategories()
    const cats = res.data || res || []
    allCategories.value = cats
    const all = { id: 0, name: '全部分类', article_count: 0, children: [] as any[] }
    const rootCats = cats.filter((c: any) => !c.parent_id)
    const childMap = new Map<number, any[]>()
    cats.forEach((c: any) => {
      if (c.parent_id) {
        if (!childMap.has(c.parent_id)) childMap.set(c.parent_id, [])
        childMap.get(c.parent_id)!.push(c)
      }
      all.article_count += (c.article_count || 0)
    })
    rootCats.forEach((c: any) => { c.children = childMap.get(c.id) || [] })
    all.children = rootCats
    categoryTree.value = [all]
  } catch {
    categoryTree.value = [{ id: 0, name: '全部分类', article_count: 0, children: [] }]
  } finally {
    treeLoading.value = false
  }
}

const loadArticles = async () => {
  listLoading.value = true
  try {
    const params: any = {}
    if (selectedCategoryId.value) params.category_id = selectedCategoryId.value
    if (searchKeyword.value) params.keyword = searchKeyword.value
    const res: any = await knowledgeAPI.listArticles(params)
    articles.value = res.data || res || []
  } catch {
    articles.value = []
  } finally {
    listLoading.value = false
  }
}

const handleNodeClick = (data: any) => {
  if (data.id === 0) {
    selectedCategoryId.value = null
    selectedCategoryName.value = ''
  } else {
    selectedCategoryId.value = data.id
    selectedCategoryName.value = data.name
  }
  loadArticles()
}

const handlePreview = async (row: any) => {
  try {
    const res: any = await knowledgeAPI.getArticle(row.id)
    previewArticle.value = res.data || res
  } catch {
    previewArticle.value = row
  }
  previewVisible.value = true
}

const handlePublish = async (row: any) => {
  if (row.is_published) return
  try {
    await knowledgeAPI.publishArticle(row.id)
    ElMessage.success('发布成功')
    loadArticles()
  } catch {
    ElMessage.error('发布失败')
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除「${row.title}」？`, '确认删除', { type: 'warning' })
    await knowledgeAPI.deleteArticle(row.id)
    ElMessage.success('删除成功')
    loadArticles()
    loadCategories()
  } catch {}
}

// ---- Category CRUD ----
const submitCategory = async () => {
  if (!categoryForm.value.name) { ElMessage.warning('请输入分类名称'); return }
  categorySubmitting.value = true
  try {
    await knowledgeAPI.createCategory(categoryForm.value)
    ElMessage.success('分类创建成功')
    showCategoryDialog.value = false
    categoryForm.value = { name: '', parent_id: null, sort_order: 0 }
    loadCategories()
  } catch {
    ElMessage.error('创建失败')
  } finally {
    categorySubmitting.value = false
  }
}

// ---- Article CRUD ----
const handleAddArticle = () => {
  articleForm.value = { id: null, title: '', category_id: selectedCategoryId.value, content_type: 'article', summary: '', content: '', tags_text: '' }
  showArticleDialog.value = true
}

const handleEditArticle = async (row: any) => {
  try {
    const res: any = await knowledgeAPI.getArticle(row.id)
    const a = res.data || res
    articleForm.value = {
      id: a.id,
      title: a.title,
      category_id: a.category_id,
      content_type: a.content_type || 'article',
      summary: a.summary || '',
      content: a.content || '',
      tags_text: (a.tags || []).join(', '),
    }
  } catch {
    articleForm.value = { id: row.id, title: row.title, category_id: row.category_id, content_type: row.content_type || 'article', summary: '', content: '', tags_text: '' }
  }
  showArticleDialog.value = true
}

const submitArticle = async () => {
  const f = articleForm.value
  if (!f.title || !f.category_id || !f.content) { ElMessage.warning('请填写标题、分类和正文'); return }
  articleSubmitting.value = true
  const payload: any = {
    title: f.title,
    category_id: f.category_id,
    content_type: f.content_type,
    summary: f.summary,
    content: f.content,
    tags: f.tags_text ? f.tags_text.split(/[,，]/).map((t: string) => t.trim()).filter(Boolean) : [],
  }
  try {
    if (f.id) {
      await knowledgeAPI.updateArticle(f.id, payload)
      ElMessage.success('更新成功')
    } else {
      await knowledgeAPI.createArticle(payload)
      ElMessage.success('创建成功')
    }
    showArticleDialog.value = false
    loadArticles()
    loadCategories()
  } catch {
    ElMessage.error('保存失败')
  } finally {
    articleSubmitting.value = false
  }
}

onMounted(() => {
  loadCategories()
  loadArticles()
})
</script>

<style scoped>
.disease-edu-page { padding: 0; }
.page-header { display: flex; justify-content: space-between; align-items: center; }
.page-title { font-size: 18px; font-weight: 600; color: #303133; }
.tree-wrapper { border-right: 1px solid #ebeef5; padding-right: 16px; min-height: 500px; }
.tree-title { font-size: 15px; font-weight: 600; color: #303133; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 2px solid #F97316; }
.tree-node { display: flex; align-items: center; justify-content: space-between; width: 100%; padding-right: 8px; }
.tree-badge :deep(.el-badge__content) { transform: scale(0.85); }
.content-area { padding-left: 4px; }
.content-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.current-category { font-size: 15px; font-weight: 600; color: #303133; }
.article-count { font-size: 13px; color: #909399; }
.preview-meta { display: flex; align-items: center; gap: 12px; font-size: 13px; color: #909399; flex-wrap: wrap; }
.preview-body { font-size: 15px; color: #303133; line-height: 1.8; }
.preview-body :deep(h3) { font-size: 16px; color: #303133; margin: 16px 0 8px; }
.preview-body :deep(p) { margin: 8px 0; }
</style>
