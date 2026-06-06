<template>
  <div class="menu-manage">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">菜单管理</span>
          <div class="header-actions">
            <el-button @click="toggleExpandAll">
              {{ expandAll ? '全部折叠' : '全部展开' }}
            </el-button>
            <el-button type="primary" @click="handleCreate(null)">
              <el-icon><Plus /></el-icon>
              新增菜单
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="menuList"
        border
        row-key="id"
        :default-expand-all="expandAll"
        :tree-props="{ children: 'children' }"
        style="width: 100%"
      >
        <el-table-column prop="name" label="菜单名称" min-width="180" show-overflow-tooltip />
        <el-table-column label="图标" width="80" align="center">
          <template #default="{ row }">
            <el-icon v-if="row.icon" :size="18">
              <component :is="row.icon" />
            </el-icon>
            <span v-else class="text-muted">--</span>
          </template>
        </el-table-column>
        <el-table-column prop="path" label="路径" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ row.path || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="component" label="组件" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <span>{{ row.component || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="类型" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.menu_type === 0" type="primary" size="small">目录</el-tag>
            <el-tag v-else-if="row.menu_type === 1" type="success" size="small">菜单</el-tag>
            <el-tag v-else-if="row.menu_type === 2" type="warning" size="small">按钮</el-tag>
            <span v-else class="text-muted">--</span>
          </template>
        </el-table-column>
        <el-table-column prop="sort_order" label="排序" width="80" align="center" />
        <el-table-column label="可见" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.visible === 1 ? 'success' : 'info'" size="small">
              {{ row.visible === 1 ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.menu_type !== 2"
              type="primary"
              link
              size="small"
              @click="handleCreate(row)"
            >
              <el-icon><Plus /></el-icon>
              新增
            </el-button>
            <el-button type="primary" link size="small" @click="handleEdit(row)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑菜单对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑菜单' : '新增菜单'"
      width="560px"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="80px"
        label-position="right"
      >
        <el-form-item label="上级菜单" prop="parent_id">
          <el-tree-select
            v-model="formData.parent_id"
            :data="parentMenuOptions"
            :props="{ label: 'name', value: 'id', children: 'children' }"
            placeholder="请选择上级菜单（留空为顶级）"
            clearable
            check-strictly
            :render-after-expand="false"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="菜单类型" prop="menu_type">
          <el-radio-group v-model="formData.menu_type">
            <el-radio :value="0">目录</el-radio>
            <el-radio :value="1">菜单</el-radio>
            <el-radio :value="2">按钮</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="菜单名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入菜单名称" maxlength="50" />
        </el-form-item>
        <el-form-item v-if="formData.menu_type !== 2" label="路径" prop="path">
          <el-input v-model="formData.path" placeholder="请输入路由路径，如 /system/user" maxlength="200" />
        </el-form-item>
        <el-form-item v-if="formData.menu_type === 1" label="组件" prop="component">
          <el-input v-model="formData.component" placeholder="请输入组件路径，如 system/UserManage" maxlength="200" />
        </el-form-item>
        <el-form-item v-if="formData.menu_type !== 2" label="图标" prop="icon">
          <el-input v-model="formData.icon" placeholder="请输入图标名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="排序" prop="sort_order">
          <el-input-number v-model="formData.sort_order" :min="0" :max="9999" controls-position="right" />
        </el-form-item>
        <el-form-item v-if="formData.menu_type !== 2" label="可见" prop="visible">
          <el-radio-group v-model="formData.visible">
            <el-radio :value="1">是</el-radio>
            <el-radio :value="0">否</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import { sysMenuAPI } from '@/api'
import type { FormInstance, FormRules } from 'element-plus'

// ---------- State ----------
const loading = ref(false)
const submitting = ref(false)
const menuList = ref<any[]>([])
const expandAll = ref(true)

// ---------- Dialog ----------
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const formData = reactive({
  parent_id: null as number | null,
  menu_type: 1,
  name: '',
  path: '',
  component: '',
  icon: '',
  sort_order: 0,
  visible: 1,
})

const formRules = reactive<FormRules>({
  name: [
    { required: true, message: '请输入菜单名称', trigger: 'blur' },
  ],
  menu_type: [
    { required: true, message: '请选择菜单类型', trigger: 'change' },
  ],
})

// ---------- Parent Menu Options (with a top-level placeholder) ----------
const parentMenuOptions = computed(() => {
  return menuList.value
})

// ---------- Toggle Expand ----------
const toggleExpandAll = () => {
  expandAll.value = !expandAll.value
  // Force re-render table by temporarily clearing and restoring data
  const data = menuList.value
  menuList.value = []
  setTimeout(() => {
    menuList.value = data
  }, 0)
}

// ---------- Load Data ----------
const loadMenus = async () => {
  loading.value = true
  try {
    const res: any = await sysMenuAPI.list()
    menuList.value = res?.data || res || []
  } catch (error) {
    console.error('加载菜单列表失败', error)
  } finally {
    loading.value = false
  }
}

// ---------- Create / Edit ----------
const handleCreate = (parentRow: any) => {
  isEdit.value = false
  editId.value = null
  formData.parent_id = parentRow ? parentRow.id : null
  formData.menu_type = parentRow ? (parentRow.menu_type === 0 ? 1 : 2) : 0
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  formData.parent_id = row.parent_id || null
  formData.menu_type = row.menu_type ?? 1
  formData.name = row.name || ''
  formData.path = row.path || ''
  formData.component = row.component || ''
  formData.icon = row.icon || ''
  formData.sort_order = row.sort_order ?? 0
  formData.visible = row.visible ?? 1
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const payload: any = {
      parent_id: formData.parent_id,
      menu_type: formData.menu_type,
      name: formData.name,
      path: formData.path,
      component: formData.component,
      icon: formData.icon,
      sort_order: formData.sort_order,
      visible: formData.visible,
    }

    if (isEdit.value && editId.value !== null) {
      await sysMenuAPI.update(editId.value, payload)
      ElMessage.success('菜单更新成功')
    } else {
      await sysMenuAPI.create(payload)
      ElMessage.success('菜单创建成功')
    }

    dialogVisible.value = false
    await loadMenus()
  } catch (error) {
    console.error('保存菜单失败', error)
  } finally {
    submitting.value = false
  }
}

// ---------- Delete ----------
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除菜单「${row.name}」吗？${row.children?.length ? '该菜单包含子菜单，将一并删除。' : ''}此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
    )
    await sysMenuAPI.delete(row.id)
    ElMessage.success('菜单已删除')
    await loadMenus()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除菜单失败', error)
    }
  }
}

// ---------- Reset Form ----------
const resetForm = () => {
  formData.parent_id = null
  formData.menu_type = 1
  formData.name = ''
  formData.path = ''
  formData.component = ''
  formData.icon = ''
  formData.sort_order = 0
  formData.visible = 1
  formRef.value?.resetFields()
}

// ---------- Init ----------
onMounted(() => {
  loadMenus()
})
</script>

<style scoped>
.menu-manage {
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

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.text-muted {
  color: #c0c4cc;
  font-size: 13px;
}
</style>
