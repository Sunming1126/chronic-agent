<template>
  <div class="user-manage">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">用户管理</span>
          <div class="header-actions">
            <el-input
              v-model="keyword"
              placeholder="搜索用户名/姓名/手机"
              clearable
              style="width: 260px; margin-right: 12px;"
              @clear="loadUsers"
              @keyup.enter="loadUsers"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
            <el-button type="primary" @click="handleCreate">
              <el-icon><Plus /></el-icon>
              新增用户
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="userList"
        border
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="username" label="用户名" min-width="120" show-overflow-tooltip />
        <el-table-column prop="name" label="姓名" min-width="100" show-overflow-tooltip />
        <el-table-column prop="phone" label="手机" min-width="120" show-overflow-tooltip />
        <el-table-column prop="email" label="邮箱" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.email || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="角色" min-width="140">
          <template #default="{ row }">
            <el-tag
              v-for="role in (row.roles || [])"
              :key="role.id || role"
              size="small"
              style="margin-right: 4px; margin-bottom: 2px;"
            >
              {{ role.name || role }}
            </el-tag>
            <span v-if="!row.roles || row.roles.length === 0" class="text-muted">--</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.created_at ? row.created_at.slice(0, 16).replace('T', ' ') : '-' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-switch
              v-model="row.status"
              :active-value="1"
              :inactive-value="0"
              active-text="启用"
              inactive-text="禁用"
              inline-prompt
              @change="handleToggleStatus(row)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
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

    <!-- 新增/编辑用户对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑用户' : '新增用户'"
      width="520px"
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
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="formData.username"
            placeholder="请输入用户名"
            :disabled="isEdit"
            maxlength="50"
          />
        </el-form-item>
        <el-form-item v-if="!isEdit" label="密码" prop="password">
          <el-input
            v-model="formData.password"
            type="password"
            placeholder="请输入密码"
            show-password
            maxlength="50"
          />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="formData.name" placeholder="请输入姓名" maxlength="50" />
        </el-form-item>
        <el-form-item label="手机" prop="phone">
          <el-input v-model="formData.phone" placeholder="请输入手机号" maxlength="20" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="formData.email" placeholder="请输入邮箱" maxlength="100" />
        </el-form-item>
        <el-form-item label="角色" prop="role_ids">
          <el-select
            v-model="formData.role_ids"
            multiple
            placeholder="请选择角色"
            style="width: 100%"
          >
            <el-option
              v-for="role in roleOptions"
              :key="role.id"
              :label="role.name"
              :value="role.id"
            />
          </el-select>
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Edit, Delete } from '@element-plus/icons-vue'
import { sysUserAPI, sysRoleAPI } from '@/api'
import type { FormInstance, FormRules } from 'element-plus'

// ---------- State ----------
const loading = ref(false)
const submitting = ref(false)
const keyword = ref('')
const userList = ref<any[]>([])
const roleOptions = ref<any[]>([])

// ---------- Dialog ----------
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const formData = reactive({
  username: '',
  password: '',
  name: '',
  phone: '',
  email: '',
  role_ids: [] as number[],
})

const formRules = reactive<FormRules>({
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度为 2-50 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 50, message: '密码长度为 6-50 个字符', trigger: 'blur' },
  ],
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' },
  ],
})

// ---------- Load Data ----------
const loadUsers = async () => {
  loading.value = true
  try {
    const res: any = await sysUserAPI.list(keyword.value || undefined)
    userList.value = res?.data || res || []
  } catch (error) {
    console.error('加载用户列表失败', error)
  } finally {
    loading.value = false
  }
}

const loadRoles = async () => {
  try {
    const res: any = await sysRoleAPI.list()
    roleOptions.value = res?.data || res || []
  } catch (error) {
    console.error('加载角色列表失败', error)
  }
}

// ---------- Create / Edit ----------
const handleCreate = () => {
  isEdit.value = false
  editId.value = null
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  formData.username = row.username || ''
  formData.password = ''
  formData.name = row.name || ''
  formData.phone = row.phone || ''
  formData.email = row.email || ''
  formData.role_ids = (row.roles || []).map((r: any) => r.id || r)
  dialogVisible.value = true
}

const handleSubmit = async () => {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const payload: any = {
      username: formData.username,
      name: formData.name,
      phone: formData.phone,
      email: formData.email,
      role_ids: formData.role_ids,
    }

    if (isEdit.value && editId.value !== null) {
      await sysUserAPI.update(editId.value, payload)
      ElMessage.success('用户更新成功')
    } else {
      payload.password = formData.password
      await sysUserAPI.create(payload)
      ElMessage.success('用户创建成功')
    }

    dialogVisible.value = false
    await loadUsers()
  } catch (error) {
    console.error('保存用户失败', error)
  } finally {
    submitting.value = false
  }
}

// ---------- Toggle Status ----------
const handleToggleStatus = async (row: any) => {
  try {
    await sysUserAPI.update(row.id, { status: row.status })
    ElMessage.success(row.status === 1 ? '用户已启用' : '用户已禁用')
  } catch (error) {
    // Revert the switch on failure
    row.status = row.status === 1 ? 0 : 1
    console.error('更新状态失败', error)
  }
}

// ---------- Delete ----------
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户「${row.username}」吗？此操作不可恢复。`,
      '删除确认',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
    )
    await sysUserAPI.delete(row.id)
    ElMessage.success('用户已删除')
    await loadUsers()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除用户失败', error)
    }
  }
}

// ---------- Reset Form ----------
const resetForm = () => {
  formData.username = ''
  formData.password = ''
  formData.name = ''
  formData.phone = ''
  formData.email = ''
  formData.role_ids = []
  formRef.value?.resetFields()
}

// ---------- Init ----------
onMounted(() => {
  loadUsers()
  loadRoles()
})
</script>

<style scoped>
.user-manage {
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
}

.text-muted {
  color: #c0c4cc;
  font-size: 13px;
}
</style>
