<template>
  <div class="agent-tool-manage">
    <!-- 顶部操作栏 -->
    <el-card shadow="never" class="top-bar">
      <div class="top-bar-inner">
        <span class="page-title">Agent工具管理</span>
        <el-button type="primary" :loading="syncing" @click="handleSync">
          <el-icon><Refresh /></el-icon>
          同步工具
        </el-button>
      </div>
    </el-card>

    <!-- 三 Tab 布局 -->
    <el-tabs v-model="activeTab" type="border-card" class="main-tabs">
      <!-- ========== Tab 1: 技能管理 ========== -->
      <el-tab-pane label="技能管理" name="skills">
        <div class="skill-layout">
          <!-- 左侧：技能列表 -->
          <div class="skill-list-panel">
            <div class="panel-header">
              <span>技能列表</span>
              <el-button type="primary" link size="small" @click="handleCreateSkill">
                <el-icon><Plus /></el-icon>新增
              </el-button>
            </div>
            <div
              v-for="skill in skillList"
              :key="skill.id"
              class="skill-item"
              :class="{ active: selectedSkillId === skill.id }"
              @click="selectSkill(skill.id)"
            >
              <el-icon><component :is="getIcon(skill.icon)" /></el-icon>
              <span class="skill-name">{{ skill.name }}</span>
              <el-badge :value="skill.tool_count" type="info" class="skill-badge" />
              <el-switch
                v-model="skill.status"
                :active-value="1"
                :inactive-value="0"
                size="small"
                @click.stop
                @change="handleSkillStatusChange(skill)"
              />
            </div>
            <el-empty v-if="!skillList.length" description="暂无技能，请先同步" :image-size="60" />
          </div>

          <!-- 右侧：技能详情编辑 -->
          <div class="skill-detail-panel">
            <template v-if="selectedSkillId">
              <el-form
                ref="skillFormRef"
                :model="skillForm"
                :rules="skillRules"
                label-width="100px"
                class="skill-form"
              >
                <div class="section-title">基本信息</div>
                <el-row :gutter="16">
                  <el-col :span="12">
                    <el-form-item label="技能编码" prop="code">
                      <el-input v-model="skillForm.code" disabled />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="显示名称" prop="name">
                      <el-input v-model="skillForm.name" placeholder="技能名称" />
                    </el-form-item>
                  </el-col>
                </el-row>
                <el-row :gutter="16">
                  <el-col :span="12">
                    <el-form-item label="图标">
                      <el-input v-model="skillForm.icon" placeholder="Element Plus 图标名" />
                    </el-form-item>
                  </el-col>
                  <el-col :span="12">
                    <el-form-item label="通用技能">
                      <el-switch v-model="skillForm.is_universal" />
                    </el-form-item>
                  </el-col>
                </el-row>
                <el-form-item label="描述">
                  <el-input v-model="skillForm.description" type="textarea" :rows="2" placeholder="技能描述" />
                </el-form-item>
                <el-form-item label="关联分组">
                  <el-select v-model="skillForm.group_codes" multiple placeholder="选择关联的工具组" style="width: 100%">
                    <el-option
                      v-for="g in groupList"
                      :key="g.code"
                      :label="g.name"
                      :value="g.code"
                    />
                  </el-select>
                </el-form-item>

                <div class="section-title">提示词配置</div>
                <el-form-item label="系统提示词">
                  <el-input
                    v-model="skillForm.system_prompt"
                    type="textarea"
                    :rows="5"
                    placeholder="该技能被激活时注入的系统提示词，用于指导 Agent 的专业行为"
                  />
                </el-form-item>
                <el-form-item label="指导文本">
                  <el-input
                    v-model="skillForm.guidance_text"
                    type="textarea"
                    :rows="3"
                    placeholder="附加领域指导文本（可选）"
                  />
                </el-form-item>

                <div class="section-title">关联工具</div>
                <el-transfer
                  v-model="skillToolIds"
                  :data="allToolsTransfer"
                  :titles="['可选工具', '已关联工具']"
                  :props="{ key: 'id', label: 'label' }"
                  filterable
                  filter-placeholder="搜索工具"
                  class="skill-transfer"
                />

                <div class="form-actions">
                  <el-button type="primary" :loading="submitting" @click="handleSkillSave">
                    保存修改
                  </el-button>
                  <el-button type="danger" plain @click="handleDeleteSkill">删除技能</el-button>
                </div>
              </el-form>
            </template>
            <el-empty v-else description="请选择左侧技能查看详情" :image-size="80" />
          </div>
        </div>
      </el-tab-pane>

      <!-- ========== Tab 2: 工具分组 ========== -->
      <el-tab-pane label="工具分组" name="groups">
        <div class="main-content">
          <div class="group-panel">
            <div class="group-header">工具分组</div>
            <div
              class="group-item"
              :class="{ active: selectedGroupId === null }"
              @click="selectGroup(null)"
            >
              <el-icon><Grid /></el-icon>
              <span class="group-name">全部工具</span>
              <el-badge :value="totalToolCount" type="info" />
            </div>
            <div
              v-for="group in groupList"
              :key="group.id"
              class="group-item"
              :class="{ active: selectedGroupId === group.id }"
              @click="selectGroup(group.id)"
            >
              <el-icon><component :is="getIcon(group.icon)" /></el-icon>
              <span class="group-name">{{ group.name }}</span>
              <div class="group-right">
                <el-badge :value="group.tool_count" type="info" />
                <el-switch
                  v-model="group.status"
                  :active-value="1"
                  :inactive-value="0"
                  size="small"
                  style="margin-left: 8px;"
                  @click.stop
                  @change="handleGroupStatusChange(group)"
                />
              </div>
            </div>

            <div class="group-actions">
              <el-button type="primary" link size="small" @click="handleCreateGroup">
                <el-icon><Plus /></el-icon>
                新增分组
              </el-button>
            </div>
          </div>

          <div class="tool-panel">
            <el-table
              v-loading="loadingTools"
              :data="groupToolList"
              border
              stripe
              style="width: 100%"
            >
              <el-table-column prop="name" label="工具名(code)" min-width="180" show-overflow-tooltip />
              <el-table-column prop="display_name" label="显示名" min-width="130" show-overflow-tooltip />
              <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
              <el-table-column label="所属组" width="120" align="center">
                <template #default="{ row }">
                  <el-tag v-if="row.group_name" size="small">{{ row.group_name }}</el-tag>
                  <span v-else class="text-muted">未分组</span>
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
                    @change="handleToolStatusChange(row)"
                  />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="120" align="center" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" link size="small" @click="handleEditTool(row)">
                    <el-icon><Edit /></el-icon>编辑
                  </el-button>
                  <el-button type="info" link size="small" @click="handleViewTool(row)">
                    <el-icon><View /></el-icon>详情
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-tab-pane>

      <!-- ========== Tab 3: 工具列表 ========== -->
      <el-tab-pane label="工具列表" name="tools">
        <el-table
          v-loading="loadingAllTools"
          :data="allToolList"
          border
          stripe
          style="width: 100%"
        >
          <el-table-column prop="name" label="工具名(code)" min-width="180" show-overflow-tooltip />
          <el-table-column prop="display_name" label="显示名" min-width="120" show-overflow-tooltip />
          <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
          <el-table-column label="所属组" width="110" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.group_name" size="small">{{ row.group_name }}</el-tag>
              <span v-else class="text-muted">未分组</span>
            </template>
          </el-table-column>
          <el-table-column label="所属技能" width="160" align="center">
            <template #default="{ row }">
              <template v-if="row.skill_names && row.skill_names.length">
                <el-tag
                  v-for="sn in row.skill_names"
                  :key="sn"
                  size="small"
                  type="warning"
                  style="margin: 2px;"
                >{{ sn }}</el-tag>
              </template>
              <span v-else class="text-muted">--</span>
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
                @change="handleToolStatusChange(row)"
              />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" align="center" fixed="right">
            <template #default="{ row }">
              <el-button type="primary" link size="small" @click="handleEditTool(row)">
                <el-icon><Edit /></el-icon>编辑
              </el-button>
              <el-button type="info" link size="small" @click="handleViewTool(row)">
                <el-icon><View /></el-icon>详情
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 工具组编辑对话框 -->
    <el-dialog
      v-model="groupDialogVisible"
      :title="groupIsEdit ? '编辑工具组' : '新增工具组'"
      width="480px"
      :close-on-click-modal="false"
      @closed="resetGroupForm"
    >
      <el-form
        ref="groupFormRef"
        :model="groupForm"
        :rules="groupRules"
        label-width="90px"
      >
        <el-form-item label="分组编码" prop="code">
          <el-input v-model="groupForm.code" placeholder="如 health_data" :disabled="groupIsEdit" />
        </el-form-item>
        <el-form-item label="显示名称" prop="name">
          <el-input v-model="groupForm.name" placeholder="如 健康数据" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="groupForm.description" type="textarea" :rows="2" placeholder="分组描述" />
        </el-form-item>
        <el-form-item label="图标">
          <el-input v-model="groupForm.icon" placeholder="Element Plus 图标名" />
        </el-form-item>
        <el-form-item label="通用工具组">
          <el-switch v-model="groupForm.is_universal" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="groupForm.sort_order" :min="0" :max="99" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="groupDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleGroupSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 工具编辑对话框 -->
    <el-dialog
      v-model="toolDialogVisible"
      title="编辑工具"
      width="520px"
      :close-on-click-modal="false"
      @closed="resetToolForm"
    >
      <el-form
        ref="toolFormRef"
        :model="toolForm"
        :rules="toolRules"
        label-width="90px"
      >
        <el-form-item label="工具名">
          <el-input :model-value="toolForm.name" disabled />
        </el-form-item>
        <el-form-item label="显示名称" prop="display_name">
          <el-input v-model="toolForm.display_name" placeholder="中文显示名" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="toolForm.description" type="textarea" :rows="3" placeholder="工具描述" />
        </el-form-item>
        <el-form-item label="所属分组">
          <el-select v-model="toolForm.group_id" placeholder="选择分组" clearable style="width: 100%">
            <el-option
              v-for="g in groupList"
              :key="g.id"
              :label="g.name"
              :value="g.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="toolForm.sort_order" :min="0" :max="99" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="toolDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleToolSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 工具详情对话框 -->
    <el-dialog
      v-model="detailDialogVisible"
      title="工具详情"
      width="560px"
    >
      <el-descriptions :column="1" border>
        <el-descriptions-item label="工具名(code)">{{ detailTool.name }}</el-descriptions-item>
        <el-descriptions-item label="显示名">{{ detailTool.display_name }}</el-descriptions-item>
        <el-descriptions-item label="所属组">
          <el-tag v-if="detailTool.group_name" size="small">{{ detailTool.group_name }}</el-tag>
          <span v-else class="text-muted">未分组</span>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="detailTool.status === 1 ? 'success' : 'danger'" size="small">
            {{ detailTool.status === 1 ? '启用' : '禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="描述">
          <div style="white-space: pre-wrap;">{{ detailTool.description || '--' }}</div>
        </el-descriptions-item>
        <el-descriptions-item label="参数">
          <pre v-if="detailTool.parameters" style="margin:0; font-size:13px;">{{ formatParams(detailTool.parameters) }}</pre>
          <span v-else class="text-muted">--</span>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 新增技能对话框 -->
    <el-dialog
      v-model="createSkillDialogVisible"
      title="新增技能"
      width="480px"
      :close-on-click-modal="false"
      @closed="resetCreateSkillForm"
    >
      <el-form
        ref="createSkillFormRef"
        :model="createSkillForm"
        :rules="createSkillRules"
        label-width="90px"
      >
        <el-form-item label="技能编码" prop="code">
          <el-input v-model="createSkillForm.code" placeholder="如 skill_health_data" />
        </el-form-item>
        <el-form-item label="显示名称" prop="name">
          <el-input v-model="createSkillForm.name" placeholder="如 健康数据管理" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createSkillForm.description" type="textarea" :rows="2" placeholder="技能描述" />
        </el-form-item>
        <el-form-item label="图标">
          <el-input v-model="createSkillForm.icon" placeholder="Element Plus 图标名" />
        </el-form-item>
        <el-form-item label="关联分组">
          <el-select v-model="createSkillForm.group_codes" multiple placeholder="选择关联的工具组" style="width: 100%">
            <el-option v-for="g in groupList" :key="g.code" :label="g.name" :value="g.code" />
          </el-select>
        </el-form-item>
        <el-form-item label="通用技能">
          <el-switch v-model="createSkillForm.is_universal" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createSkillDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleCreateSkillSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Refresh, Grid, Plus, Edit, View, Calendar,
  DataLine, FirstAidKit, Food, User, Bell, Setting, Tools,
  SetUp, Monitor, Notebook, Connection, HomeFilled,
} from '@element-plus/icons-vue'
import { agentToolAPI, agentSkillAPI } from '@/api'
import type { FormInstance, FormRules } from 'element-plus'

// 图标映射
const iconMap: Record<string, any> = {
  DataLine, FirstAidKit, Food, User, Bell, Setting, Tools,
  SetUp, Monitor, Notebook, Connection, HomeFilled, Grid, Calendar,
}
const getIcon = (name: string) => iconMap[name] || SetUp

// ---------- State ----------
const activeTab = ref('skills')
const loadingTools = ref(false)
const loadingAllTools = ref(false)
const syncing = ref(false)
const submitting = ref(false)
const selectedGroupId = ref<number | null>(null)
const selectedSkillId = ref<number | null>(null)
const groupList = ref<any[]>([])
const groupToolList = ref<any[]>([])
const allToolList = ref<any[]>([])
const skillList = ref<any[]>([])

const totalToolCount = computed(() => groupList.value.reduce((sum, g) => sum + (g.tool_count || 0), 0))

// ---------- Load ----------
const loadGroups = async () => {
  try {
    const res: any = await agentToolAPI.getGroups()
    groupList.value = res?.data || res || []
  } catch (e) {
    console.error('加载工具组失败', e)
  }
}

const loadGroupTools = async () => {
  loadingTools.value = true
  try {
    const res: any = await agentToolAPI.getTools(selectedGroupId.value ?? undefined)
    groupToolList.value = res?.data || res || []
  } catch (e) {
    console.error('加载工具列表失败', e)
  } finally {
    loadingTools.value = false
  }
}

const loadAllTools = async () => {
  loadingAllTools.value = true
  try {
    const res: any = await agentToolAPI.getTools()
    const tools = res?.data || res || []
    // 构建工具 -> 技能名映射
    const toolSkillMap: Record<number, string[]> = {}
    for (const skill of skillList.value) {
      if (!skill.id) continue
      try {
        const toolRes: any = await agentSkillAPI.getSkillTools(skill.id)
        const skillTools = toolRes?.data || toolRes || []
        for (const t of skillTools) {
          if (!toolSkillMap[t.id]) toolSkillMap[t.id] = []
          toolSkillMap[t.id].push(skill.name)
        }
      } catch { /* ignore */ }
    }
    allToolList.value = tools.map((t: any) => ({
      ...t,
      skill_names: toolSkillMap[t.id] || [],
    }))
  } catch (e) {
    console.error('加载全量工具失败', e)
  } finally {
    loadingAllTools.value = false
  }
}

const loadSkills = async () => {
  try {
    const res: any = await agentSkillAPI.getSkills()
    skillList.value = res?.data || res || []
  } catch (e) {
    console.error('加载技能失败', e)
  }
}

const selectGroup = (id: number | null) => {
  selectedGroupId.value = id
  loadGroupTools()
}

// ---------- Skill Detail ----------
const skillForm = reactive({
  code: '',
  name: '',
  description: '',
  icon: '',
  system_prompt: '',
  guidance_text: '',
  group_codes: [] as string[],
  is_universal: false,
})
const skillFormRef = ref<FormInstance>()
const skillRules = reactive<FormRules>({
  name: [{ required: true, message: '请输入技能名称', trigger: 'blur' }],
})

const skillToolIds = ref<number[]>([])

const allToolsTransfer = computed(() => {
  return (allToolList.value.length ? allToolList.value : groupToolList.value).map((t: any) => ({
    id: t.id,
    label: `${t.display_name || t.name}`,
  }))
})

const selectSkill = async (id: number) => {
  selectedSkillId.value = id
  try {
    const res: any = await agentSkillAPI.getSkill(id)
    const skill = res?.data || res
    skillForm.code = skill.code
    skillForm.name = skill.name
    skillForm.description = skill.description || ''
    skillForm.icon = skill.icon || ''
    skillForm.system_prompt = skill.system_prompt || ''
    skillForm.guidance_text = skill.guidance_text || ''
    skillForm.group_codes = skill.group_codes || []
    skillForm.is_universal = skill.is_universal || false
    skillToolIds.value = (skill.tools || []).map((t: any) => t.id)
  } catch (e) {
    console.error('加载技能详情失败', e)
  }
}

const handleSkillStatusChange = async (skill: any) => {
  try {
    await agentSkillAPI.updateSkill(skill.id, { status: skill.status })
    ElMessage.success(skill.status === 1 ? '已启用' : '已禁用')
  } catch (e) {
    skill.status = skill.status === 1 ? 0 : 1
    console.error('更新状态失败', e)
  }
}

const handleSkillSave = async () => {
  if (!skillFormRef.value) return
  const valid = await skillFormRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const { code, ...payload } = skillForm
    await agentSkillAPI.updateSkill(selectedSkillId.value!, payload)
    await agentSkillAPI.updateSkillTools(selectedSkillId.value!, skillToolIds.value)
    ElMessage.success('技能保存成功')
    await loadSkills()
  } catch (e) {
    console.error('保存技能失败', e)
  } finally {
    submitting.value = false
  }
}

const handleDeleteSkill = async () => {
  try {
    await ElMessageBox.confirm('确定要删除该技能吗？删除后工具关联将解除。', '删除确认', {
      confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning',
    })
  } catch { return }

  try {
    await agentSkillAPI.deleteSkill(selectedSkillId.value!)
    ElMessage.success('技能已删除')
    selectedSkillId.value = null
    await loadSkills()
  } catch (e) {
    console.error('删除技能失败', e)
  }
}

// ---------- Create Skill Dialog ----------
const createSkillDialogVisible = ref(false)
const createSkillFormRef = ref<FormInstance>()
const createSkillForm = reactive({
  code: '',
  name: '',
  description: '',
  icon: '',
  group_codes: [] as string[],
  is_universal: false,
})
const createSkillRules = reactive<FormRules>({
  code: [{ required: true, message: '请输入技能编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入技能名称', trigger: 'blur' }],
})

const handleCreateSkill = () => {
  createSkillDialogVisible.value = true
}

const handleCreateSkillSubmit = async () => {
  if (!createSkillFormRef.value) return
  const valid = await createSkillFormRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    await agentSkillAPI.createSkill({ ...createSkillForm })
    ElMessage.success('技能创建成功')
    createSkillDialogVisible.value = false
    await loadSkills()
  } catch (e) {
    console.error('创建技能失败', e)
  } finally {
    submitting.value = false
  }
}

const resetCreateSkillForm = () => {
  createSkillForm.code = ''
  createSkillForm.name = ''
  createSkillForm.description = ''
  createSkillForm.icon = ''
  createSkillForm.group_codes = []
  createSkillForm.is_universal = false
  createSkillFormRef.value?.resetFields()
}

// ---------- Sync ----------
const handleSync = async () => {
  try {
    await ElMessageBox.confirm('将从代码中同步工具、分组和默认技能到数据库，是否继续？', '同步确认', {
      confirmButtonText: '确定', cancelButtonText: '取消', type: 'info',
    })
  } catch { return }

  syncing.value = true
  try {
    const res: any = await agentToolAPI.syncTools()
    const data = res?.data || res
    ElMessage.success(
      `同步完成: 新增 ${data.synced_groups || 0} 个分组, ${data.synced_tools || 0} 个工具, ${data.synced_skills || 0} 个技能`
    )
    await loadGroups()
    await loadSkills()
    await loadGroupTools()
    await loadAllTools()
  } catch (e) {
    console.error('同步失败', e)
  } finally {
    syncing.value = false
  }
}

// ---------- Group CRUD ----------
const groupDialogVisible = ref(false)
const groupIsEdit = ref(false)
const groupEditId = ref<number | null>(null)
const groupFormRef = ref<FormInstance>()

const groupForm = reactive({
  code: '',
  name: '',
  description: '',
  icon: '',
  is_universal: false,
  sort_order: 0,
})

const groupRules = reactive<FormRules>({
  code: [{ required: true, message: '请输入分组编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入显示名称', trigger: 'blur' }],
})

const handleCreateGroup = () => {
  groupIsEdit.value = false
  groupEditId.value = null
  groupDialogVisible.value = true
}

const handleGroupStatusChange = async (group: any) => {
  try {
    await agentToolAPI.updateGroup(group.id, { status: group.status })
    ElMessage.success(group.status === 1 ? '已启用' : '已禁用')
  } catch (e) {
    group.status = group.status === 1 ? 0 : 1
    console.error('更新状态失败', e)
  }
}

const handleGroupSubmit = async () => {
  if (!groupFormRef.value) return
  const valid = await groupFormRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (groupIsEdit.value && groupEditId.value !== null) {
      const { code, ...rest } = groupForm
      await agentToolAPI.updateGroup(groupEditId.value, rest)
      ElMessage.success('工具组更新成功')
    } else {
      await agentToolAPI.createGroup({ ...groupForm })
      ElMessage.success('工具组创建成功')
    }
    groupDialogVisible.value = false
    await loadGroups()
  } catch (e) {
    console.error('保存工具组失败', e)
  } finally {
    submitting.value = false
  }
}

const resetGroupForm = () => {
  groupForm.code = ''
  groupForm.name = ''
  groupForm.description = ''
  groupForm.icon = ''
  groupForm.is_universal = false
  groupForm.sort_order = 0
  groupFormRef.value?.resetFields()
}

// ---------- Tool Edit ----------
const toolDialogVisible = ref(false)
const toolEditId = ref<number | null>(null)
const toolFormRef = ref<FormInstance>()

const toolForm = reactive({
  name: '',
  display_name: '',
  description: '',
  group_id: null as number | null,
  sort_order: 0,
})

const toolRules = reactive<FormRules>({
  display_name: [{ required: true, message: '请输入显示名称', trigger: 'blur' }],
})

const handleEditTool = (row: any) => {
  toolEditId.value = row.id
  toolForm.name = row.name
  toolForm.display_name = row.display_name
  toolForm.description = row.description || ''
  toolForm.group_id = row.group_id
  toolForm.sort_order = row.sort_order || 0
  toolDialogVisible.value = true
}

const handleToolSubmit = async () => {
  if (!toolFormRef.value) return
  const valid = await toolFormRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const { name, ...payload } = toolForm
    await agentToolAPI.updateTool(toolEditId.value!, payload)
    ElMessage.success('工具更新成功')
    toolDialogVisible.value = false
    await loadGroupTools()
    await loadAllTools()
    await loadGroups()
  } catch (e) {
    console.error('保存工具失败', e)
  } finally {
    submitting.value = false
  }
}

const resetToolForm = () => {
  toolForm.name = ''
  toolForm.display_name = ''
  toolForm.description = ''
  toolForm.group_id = null
  toolForm.sort_order = 0
  toolFormRef.value?.resetFields()
}

// ---------- Tool Status ----------
const handleToolStatusChange = async (row: any) => {
  try {
    await agentToolAPI.toggleToolStatus(row.id, row.status)
    ElMessage.success(row.status === 1 ? '已启用' : '已禁用')
  } catch (e) {
    row.status = row.status === 1 ? 0 : 1
    console.error('更新状态失败', e)
  }
}

// ---------- Tool Detail ----------
const detailDialogVisible = ref(false)
const detailTool = ref<any>({})

const handleViewTool = (row: any) => {
  detailTool.value = row
  detailDialogVisible.value = true
}

const formatParams = (params: string) => {
  try {
    return JSON.stringify(JSON.parse(params), null, 2)
  } catch {
    return params
  }
}

// ---------- Tab Change ----------
watch(activeTab, (tab) => {
  if (tab === 'groups') {
    loadGroupTools()
  } else if (tab === 'tools') {
    loadAllTools()
  }
})

// ---------- Init ----------
onMounted(async () => {
  await loadGroups()
  await loadSkills()
  await loadAllTools()
})
</script>

<style scoped>
.agent-tool-manage {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.top-bar :deep(.el-card__body) {
  padding: 12px 20px;
}

.top-bar-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.main-tabs :deep(.el-tabs__content) {
  padding: 16px;
}

/* ── 技能管理布局 ── */
.skill-layout {
  display: flex;
  gap: 16px;
  min-height: 500px;
}

.skill-list-panel {
  width: 260px;
  flex-shrink: 0;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  overflow-y: auto;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
}

.skill-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;
  border-bottom: 1px solid #f5f5f5;
}

.skill-item:hover {
  background: #f5f7fa;
}

.skill-item.active {
  background: #FFF7ED;
  color: #F97316;
}

.skill-name {
  flex: 1;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.skill-badge {
  margin-right: 8px;
}

.skill-detail-panel {
  flex: 1;
  min-width: 0;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 20px;
  overflow-y: auto;
}

.skill-form {
  max-width: 800px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 16px 0 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}

.section-title:first-child {
  margin-top: 0;
}

.skill-transfer {
  width: 100%;
  margin-bottom: 16px;
}

.skill-transfer :deep(.el-transfer-panel) {
  width: 280px;
}

.form-actions {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
  display: flex;
  gap: 12px;
}

/* ── 工具分组布局（保留原有） ── */
.main-content {
  display: flex;
  gap: 12px;
  min-height: 0;
}

.group-panel {
  width: 280px;
  flex-shrink: 0;
  background: #fff;
  border-radius: 4px;
  border: 1px solid #ebeef5;
  overflow-y: auto;
}

.group-header {
  padding: 14px 16px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
}

.group-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  cursor: pointer;
  transition: background 0.2s;
  border-bottom: 1px solid #f5f5f5;
}

.group-item:hover {
  background: #f5f7fa;
}

.group-item.active {
  background: #FFF7ED;
  color: #F97316;
}

.group-name {
  flex: 1;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.group-right {
  display: flex;
  align-items: center;
}

.group-actions {
  padding: 12px 16px;
  text-align: center;
}

.tool-panel {
  flex: 1;
  min-width: 0;
  background: #fff;
  border-radius: 4px;
  border: 1px solid #ebeef5;
  padding: 16px;
}

.text-muted {
  color: #c0c4cc;
  font-size: 13px;
}
</style>
