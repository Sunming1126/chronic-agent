<template>
  <div class="role-manage">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">角色管理</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新增角色
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="roleList"
        border
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="code" label="角色编码" min-width="120" show-overflow-tooltip />
        <el-table-column prop="name" label="角色名称" min-width="120" show-overflow-tooltip />
        <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" size="small">
              {{ row.status === 1 ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" align="center" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="handleEdit(row)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button type="warning" link size="small" @click="handleAssignMenu(row)">
              <el-icon><Menu /></el-icon>
              分配菜单
            </el-button>
            <el-button type="danger" link size="small" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑角色对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑角色' : '新增角色'"
      width="480px"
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
        <el-form-item label="角色编码" prop="code">
          <el-input
            v-model="formData.code"
            placeholder="请输入角色编码，如 admin"
            :disabled="isEdit"
            maxlength="50"
          />
        </el-form-item>
        <el-form-item label="角色名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入角色名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            placeholder="请输入角色描述"
            :rows="3"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 分配菜单对话框 -->
    <el-dialog
      v-model="menuDialogVisible"
      title="分配菜单权限"
      width="480px"
      :close-on-click-modal="false"
    >
      <div v-loading="menuLoading" class="menu-tree-wrapper">
        <el-input
          v-model="menuFilterText"
          placeholder="搜索菜单"
          clearable
          style="margin-bottom: 12px;"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-tree
          ref="menuTreeRef"
          :data="menuTree"
          :props="menuTreeProps"
          show-checkbox
          node-key="id"
          :default-expand-all="true"
          :check-strictly="false"
          :filter-node-method="filterMenuNode"
          highlight-current
        />
      </div>
      <template #footer>
        <el-button @click="menuDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="menuSubmitting" @click="handleMenuSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Search, Menu } from '@element-plus/icons-vue'
import { sysRoleAPI, sysMenuAPI } from '@/api'
import type { FormInstance, FormRules } from 'element-plus'
import type { ElTree } from 'element-plus'

// ---------- State ----------
const loading = ref(false)
const submitting = ref(false)
const roleList = ref<any[]>([])

// ---------- Role Dialog ----------
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const formData = reactive({
  code: '',
  name: '',
  description: '',
})

const formRules = reactive<FormRules>({
  code: [
    { required: true, message: '请输入角色编码', trigger: 'blur' },
    { min: 2, max: 50, message: '角色编码长度为 2-50 个字符', trigger: 'blur' },
  ],
  name: [
    { required: true, message: '请输入角色名称', trigger: 'blur' },
  ],
})

// ---------- Menu Assignment Dialog ----------
const menuDialogVisible = ref(false)
const menuLoading = ref(false)
const menuSubmitting = ref(false)
const menuTree = ref<any[]>([])
const menuFilterText = ref('')
const menuTreeRef = ref<InstanceType<typeof ElTree>>()
const currentRoleId = ref<number | null>(null)

const menuTreeProps = {
  children: 'children',
  label: 'name',
}

// Filter menu tree nodes
const filterMenuNode = (value: string, data: any) => {
  if (!value) return true
  return data.name?.includes(value)
}

watch(menuFilterText, (val) => {
  menuTreeRef.value?.filter(val)
})

// ---------- Load Data ----------
const loadRoles = async () => {
  loading.value = true
  try {
    const res: any = await sysRoleAPI.list()
    roleList.value = res?.data || res || []
  } catch (error) {
    console.error('加载角色列表失败', error)
  } finally {
    loading.value = false
  }
}

const loadMenuTree = async () => {
  menuLoading.value = true
  try {
    const res: any = await sysMenuAPI.tree()
    menuTree.value = res?.data || res || []
  } catch (error) {
    console.error('加载菜单树失败', error)
  } finally {
    menuLoading.value = false
  }
}

// ---------- Create / Edit Role ----------
const handleCreate = () => {
  isEdit.value = false
  editId.value = null
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  formData.code = row.code || ''
  formData.name = row.name || ''
  formData.description = row.description || ''
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const payload = {
      code: formData.code,
      name: formData.name,
      description: formData.description,
    }

    if (isEdit.value && editId.value !== null) {
      await sysRoleAPI.update(editId.value, payload)
      ElMessage.success('角色更新成功')
    } else {
      await sysRoleAPI.create(payload)
      ElMessage.success('角色创建成功')
    }

    dialogVisible.value = false
    await loadRoles()
  } catch (error) {
    console.error('保存角色失败', error)
  } finally {
    submitting.value = false
  }
}

// ---------- Menu Assignment ----------
const handleAssignMenu = async (row: any) => {
  currentRoleId.value = row.id
  menuFilterText.value = ''
  menuDialogVisible.value = true

  await loadMenuTree()

  // Set checked menu IDs from the role's existing menu_ids
  const checkedIds: number[] = row.menu_ids || []
  menuTreeRef.value?.setCheckedKeys(checkedIds, false)
}

const handleMenuSubmit = async () => {
  if (currentRoleId.value === null) return

  menuSubmitting.value = true
  try {
    const checkedKeys = menuTreeRef.value?.getCheckedKeys(false) || []
    const halfCheckedKeys = menuTreeRef.value?.getHalfCheckedKeys() || []
    const menuIds = [...checkedKeys, ...halfCheckedKeys]

    await sysRoleAPI.update(currentRoleId.value, { menu_ids: menuIds })
    ElMessage.success('菜单权限分配成功')
    menuDialogVisible.value = false
    await loadRoles()
  } catch (error) {
    console.error('分配菜单失败', error)
  } finally {
    menuSubmitting.value = false
  }
}

// ---------- Delete ----------
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除角色「${row.name}」吗？此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
    )
    await sysRoleAPI.delete(row.id)
    ElMessage.success('角色已删除')
    await loadRoles()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除角色失败', error)
    }
  }
}

// ---------- Reset Form ----------
const resetForm = () => {
  formData.code = ''
  formData.name = ''
  formData.description = ''
  formRef.value?.resetFields()
}

// ---------- Init ----------
onMounted(() => {
  loadRoles()
})
</script>

<style scoped>
.role-manage {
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

.menu-tree-wrapper {
  max-height: 400px;
  overflow-y: auto;
}
</style>
