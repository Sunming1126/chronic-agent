<template>
  <div class="followup-path-editor">
    <!-- Top Toolbar -->
    <el-card shadow="hover" class="toolbar-card">
      <div class="toolbar">
        <div class="toolbar-left">
          <el-input v-model="pathName" placeholder="随访路径名称" style="width: 220px;" />
          <el-select v-model="diseaseType" placeholder="疾病类型" style="width: 140px; margin-left: 12px;">
            <el-option label="糖尿病" value="diabetes" />
            <el-option label="高血压" value="hypertension" />
            <el-option label="糖尿病+高血压" value="both" />
            <el-option label="冠心病" value="chd" />
            <el-option label="慢阻肺" value="copd" />
          </el-select>
          <el-tag :type="pathEnabled ? 'success' : 'info'" style="margin-left: 16px;">
            {{ pathEnabled ? '已启用' : '未启用' }}
          </el-tag>
          <el-switch v-model="pathEnabled" style="margin-left: 8px;" />
        </div>
        <div class="toolbar-right">
          <el-button @click="handleClear">清空画布</el-button>
          <el-button type="primary" :loading="saving" @click="handleSave">
            <el-icon style="margin-right: 4px;"><Check /></el-icon>保存路径
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- Main Layout: Palette | Canvas | Properties -->
    <div class="editor-body">
      <!-- Left Sidebar: Node Palette -->
      <div class="palette-panel">
        <div class="panel-title">节点面板</div>
        <div class="palette-list">
          <div
            v-for="nt in nodeTypes"
            :key="nt.type"
            class="palette-item"
            :style="{ borderLeftColor: nt.color }"
            @click="addNode(nt.type)"
          >
            <span class="palette-icon">{{ nt.icon }}</span>
            <span class="palette-label">{{ nt.label }}</span>
          </div>
        </div>
        <div class="palette-hint">点击添加节点到画布</div>
      </div>

      <!-- Center: Canvas -->
      <div class="canvas-panel" ref="canvasRef" @click.self="deselectNode">
        <div class="canvas-area">
          <!-- SVG Connections -->
          <svg class="connections-svg" :width="canvasWidth" :height="canvasHeight">
            <line
              v-for="(conn, ci) in connections"
              :key="ci"
              :x1="conn.x1" :y1="conn.y1"
              :x2="conn.x2" :y2="conn.y2"
              stroke="#c0c4cc"
              stroke-width="2"
              stroke-dasharray="6,3"
              marker-end="url(#arrowhead)"
            />
            <defs>
              <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="10" refY="3.5" orient="auto">
                <polygon points="0 0, 10 3.5, 0 7" fill="#c0c4cc" />
              </marker>
            </defs>
          </svg>

          <!-- Nodes -->
          <div
            v-for="node in nodes"
            :key="node.id"
            class="canvas-node"
            :class="{ selected: selectedNodeId === node.id }"
            :style="{
              left: node.x + 'px',
              top: node.y + 'px',
              borderColor: getNodeType(node.type)?.color || '#F97316',
              background: getNodeBg(node.type),
            }"
            @click.stop="selectNode(node.id)"
            @mousedown.stop="startDrag($event, node)"
          >
            <span class="node-icon">{{ getNodeType(node.type)?.icon }}</span>
            <div class="node-info">
              <div class="node-label">{{ node.label }}</div>
              <div class="node-type-tag">{{ getNodeType(node.type)?.label }}</div>
            </div>
            <el-icon
              class="node-delete"
              @click.stop="deleteNode(node.id)"
            ><Close /></el-icon>
          </div>

          <!-- Empty state -->
          <div v-if="nodes.length === 0" class="canvas-empty">
            <el-icon :size="48" color="#dcdfe6"><Connection /></el-icon>
            <p>从左侧面板点击添加节点</p>
          </div>
        </div>
      </div>

      <!-- Right Sidebar: Properties -->
      <div class="properties-panel">
        <div class="panel-title">属性编辑</div>
        <template v-if="selectedNode">
          <el-form label-width="80px" label-position="top" size="small" class="prop-form">
            <el-form-item label="节点名称">
              <el-input v-model="selectedNode.label" />
            </el-form-item>

            <!-- Follow-up node -->
            <template v-if="selectedNode.type === 'followup'">
              <el-form-item label="随访类型">
                <el-select v-model="selectedNode.props.followup_type" style="width: 100%;">
                  <el-option label="电话随访" value="phone" />
                  <el-option label="上门随访" value="visit" />
                  <el-option label="线上随访" value="online" />
                  <el-option label="视频随访" value="video" />
                </el-select>
              </el-form-item>
              <el-form-item label="模板">
                <el-select v-model="selectedNode.props.template" style="width: 100%;">
                  <el-option label="标准随访模板" value="standard" />
                  <el-option label="术后随访模板" value="post_surgery" />
                  <el-option label="慢病管理模板" value="chronic" />
                </el-select>
              </el-form-item>
              <el-form-item label="间隔天数">
                <el-input-number v-model="selectedNode.props.days_after" :min="0" :max="365" style="width: 100%;" />
              </el-form-item>
            </template>

            <!-- Questionnaire node -->
            <template v-if="selectedNode.type === 'questionnaire'">
              <el-form-item label="问卷ID">
                <el-input-number v-model="selectedNode.props.questionnaire_id" :min="1" style="width: 100%;" />
              </el-form-item>
              <el-form-item label="问卷名称">
                <el-input v-model="selectedNode.props.questionnaire_name" placeholder="可选描述" />
              </el-form-item>
            </template>

            <!-- Condition node -->
            <template v-if="selectedNode.type === 'condition'">
              <el-form-item label="判断字段">
                <el-select v-model="selectedNode.props.field" style="width: 100%;">
                  <el-option label="血糖值" value="glucose" />
                  <el-option label="血压收缩压" value="systolic" />
                  <el-option label="血压舒张压" value="diastolic" />
                  <el-option label="BMI" value="bmi" />
                  <el-option label="问卷得分" value="score" />
                  <el-option label="年龄" value="age" />
                  <el-option label="用药依从性" value="adherence" />
                </el-select>
              </el-form-item>
              <el-form-item label="运算符">
                <el-select v-model="selectedNode.props.operator" style="width: 100%;">
                  <el-option label="大于 >" value="gt" />
                  <el-option label="大于等于 >=" value="gte" />
                  <el-option label="等于 =" value="eq" />
                  <el-option label="小于 <" value="lt" />
                  <el-option label="小于等于 <=" value="lte" />
                  <el-option label="不等于 !=" value="ne" />
                </el-select>
              </el-form-item>
              <el-form-item label="阈值">
                <el-input v-model="selectedNode.props.value" placeholder="输入比较值" />
              </el-form-item>
            </template>

            <!-- Action node -->
            <template v-if="selectedNode.type === 'action'">
              <el-form-item label="动作类型">
                <el-select v-model="selectedNode.props.action_type" style="width: 100%;">
                  <el-option label="发送通知" value="notify" />
                  <el-option label="创建预警" value="alert" />
                  <el-option label="推送教育" value="education" />
                  <el-option label="分配任务" value="assign_task" />
                  <el-option label="更新标签" value="update_tag" />
                </el-select>
              </el-form-item>
              <el-form-item label="渠道">
                <el-select v-model="selectedNode.props.config_channel" style="width: 100%;">
                  <el-option label="短信" value="sms" />
                  <el-option label="微信" value="wechat" />
                  <el-option label="APP" value="app" />
                  <el-option label="系统内通知" value="system" />
                </el-select>
              </el-form-item>
              <el-form-item label="备注">
                <el-input v-model="selectedNode.props.config_note" type="textarea" :rows="2" placeholder="动作配置说明" />
              </el-form-item>
            </template>

            <!-- Start / End nodes -->
            <template v-if="selectedNode.type === 'start'">
              <el-form-item label="触发条件">
                <el-select v-model="selectedNode.props.trigger" style="width: 100%;">
                  <el-option label="患者入组时" value="enrollment" />
                  <el-option label="手动触发" value="manual" />
                  <el-option label="定时触发" value="scheduled" />
                </el-select>
              </el-form-item>
            </template>

            <template v-if="selectedNode.type === 'end'">
              <el-form-item label="结束动作">
                <el-select v-model="selectedNode.props.end_action" style="width: 100%;">
                  <el-option label="无" value="none" />
                  <el-option label="生成报告" value="report" />
                  <el-option label="发送通知" value="notify" />
                </el-select>
              </el-form-item>
            </template>

            <!-- Connection management -->
            <el-divider>连接管理</el-divider>
            <el-form-item label="连接到">
              <el-select
                v-model="selectedNode.next"
                placeholder="选择下一个节点"
                clearable
                style="width: 100%;"
              >
                <el-option
                  v-for="n in otherNodes"
                  :key="n.id"
                  :label="n.label"
                  :value="n.id"
                />
              </el-select>
            </el-form-item>
          </el-form>
        </template>
        <div v-else class="prop-empty">
          <el-icon :size="36" color="#dcdfe6"><Setting /></el-icon>
          <p>选择节点以编辑属性</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Check, Close, Connection, Setting } from '@element-plus/icons-vue'
import { followupPathAPI } from '@/api/index'

// --- Node Type Definitions ---
interface NodeType {
  type: string
  label: string
  icon: string
  color: string
}

const nodeTypes: NodeType[] = [
  { type: 'start', label: '开始', icon: '\u25B6', color: '#67C23A' },
  { type: 'followup', label: '随访', icon: '\uD83D\uDCDE', color: '#F97316' },
  { type: 'questionnaire', label: '问卷', icon: '\uD83D\uDCCB', color: '#E6A23C' },
  { type: 'condition', label: '条件', icon: '\u2753', color: '#F56C6C' },
  { type: 'action', label: '动作', icon: '\u26A1', color: '#9B59B6' },
  { type: 'end', label: '结束', icon: '\u23F9', color: '#909399' },
]

const getNodeType = (type: string) => nodeTypes.find(nt => nt.type === type)

const getNodeBg = (type: string) => {
  const colors: Record<string, string> = {
    start: 'rgba(103,194,58,0.08)',
    followup: 'rgba(64,158,255,0.08)',
    questionnaire: 'rgba(230,162,60,0.08)',
    condition: 'rgba(245,108,108,0.08)',
    action: 'rgba(155,89,182,0.08)',
    end: 'rgba(144,147,153,0.08)',
  }
  return colors[type] || '#fff'
}

// --- Path State ---
const pathName = ref('')
const diseaseType = ref('diabetes')
const pathEnabled = ref(false)
const saving = ref(false)

interface FlowNode {
  id: string
  type: string
  label: string
  x: number
  y: number
  next: string | null
  props: Record<string, any>
}

const nodes = ref<FlowNode[]>([])
const selectedNodeId = ref<string | null>(null)
let nodeCounter = 0

const canvasRef = ref<HTMLDivElement>()
const canvasWidth = ref(800)
const canvasHeight = ref(600)

// --- Computed ---
const selectedNode = computed(() =>
  nodes.value.find(n => n.id === selectedNodeId.value) || null
)

const otherNodes = computed(() =>
  nodes.value.filter(n => n.id !== selectedNodeId.value)
)

const connections = computed(() => {
  const conns: { x1: number; y1: number; x2: number; y2: number }[] = []
  const nodeW = 180
  const nodeH = 56
  for (const node of nodes.value) {
    if (node.next) {
      const target = nodes.value.find(n => n.id === node.next)
      if (target) {
        conns.push({
          x1: node.x + nodeW / 2,
          y1: node.y + nodeH,
          x2: target.x + nodeW / 2,
          y2: target.y,
        })
      }
    }
  }
  return conns
})

// --- Node Management ---
const addNode = (type: string) => {
  nodeCounter++
  const nt = getNodeType(type)
  const offsetX = 60 + (nodeCounter % 4) * 200
  const offsetY = 40 + Math.floor(nodeCounter / 4) * 120 + (nodeCounter % 3) * 30
  const newNode: FlowNode = {
    id: `node_${Date.now()}_${nodeCounter}`,
    type,
    label: `${nt?.label || type} ${nodeCounter}`,
    x: Math.min(offsetX, canvasWidth.value - 200),
    y: Math.min(offsetY, canvasHeight.value - 80),
    next: null,
    props: getDefaultProps(type),
  }
  nodes.value.push(newNode)
  selectedNodeId.value = newNode.id
}

const getDefaultProps = (type: string): Record<string, any> => {
  switch (type) {
    case 'start': return { trigger: 'enrollment' }
    case 'followup': return { followup_type: 'phone', template: 'standard', days_after: 7 }
    case 'questionnaire': return { questionnaire_id: null, questionnaire_name: '' }
    case 'condition': return { field: 'glucose', operator: 'gt', value: '' }
    case 'action': return { action_type: 'notify', config_channel: 'wechat', config_note: '' }
    case 'end': return { end_action: 'none' }
    default: return {}
  }
}

const selectNode = (id: string) => {
  selectedNodeId.value = id
}

const deselectNode = () => {
  selectedNodeId.value = null
}

const deleteNode = (id: string) => {
  nodes.value = nodes.value.filter(n => n.id !== id)
  for (const n of nodes.value) {
    if (n.next === id) n.next = null
  }
  if (selectedNodeId.value === id) selectedNodeId.value = null
}

// --- Drag ---
let dragNode: FlowNode | null = null
let dragOffsetX = 0
let dragOffsetY = 0

const startDrag = (e: MouseEvent, node: FlowNode) => {
  dragNode = node
  const rect = canvasRef.value?.getBoundingClientRect()
  if (!rect) return
  dragOffsetX = e.clientX - rect.left - node.x
  dragOffsetY = e.clientY - rect.top - node.y
  document.addEventListener('mousemove', onDrag)
  document.addEventListener('mouseup', stopDrag)
}

const onDrag = (e: MouseEvent) => {
  if (!dragNode || !canvasRef.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  const newX = e.clientX - rect.left - dragOffsetX
  const newY = e.clientY - rect.top - dragOffsetY
  dragNode.x = Math.max(0, Math.min(newX, canvasWidth.value - 180))
  dragNode.y = Math.max(0, Math.min(newY, canvasHeight.value - 60))
}

const stopDrag = () => {
  dragNode = null
  document.removeEventListener('mousemove', onDrag)
  document.removeEventListener('mouseup', stopDrag)
}

// --- Actions ---
const handleSave = async () => {
  if (!pathName.value) {
    ElMessage.warning('请输入路径名称')
    return
  }
  saving.value = true
  try {
    const payload = {
      name: pathName.value,
      disease_type: diseaseType.value,
      enabled: pathEnabled.value,
      nodes: nodes.value.map(n => ({
        id: n.id,
        type: n.type,
        label: n.label,
        x: n.x,
        y: n.y,
        next: n.next,
        props: n.props,
      })),
    }
    await followupPathAPI.create(payload)
    ElMessage.success('路径保存成功')
  } catch {
    ElMessage.error('路径保存失败')
  } finally {
    saving.value = false
  }
}

const handleClear = async () => {
  if (nodes.value.length === 0) return
  try {
    await ElMessageBox.confirm('确定清空画布上所有节点吗？', '确认清空', { type: 'warning' })
    nodes.value = []
    selectedNodeId.value = null
    nodeCounter = 0
  } catch {}
}

// --- Lifecycle ---
onMounted(() => {
  if (canvasRef.value) {
    canvasWidth.value = canvasRef.value.clientWidth || 800
    canvasHeight.value = Math.max(canvasRef.value.clientHeight, 600)
  }
})
</script>

<style scoped>
.followup-path-editor { padding: 0; display: flex; flex-direction: column; height: 100%; }

.toolbar-card :deep(.el-card__body) { padding: 12px 20px; }
.toolbar { display: flex; justify-content: space-between; align-items: center; }
.toolbar-left { display: flex; align-items: center; }
.toolbar-right { display: flex; gap: 8px; }

.editor-body { display: flex; flex: 1; margin-top: 16px; gap: 16px; min-height: 600px; }

/* Palette */
.palette-panel {
  width: 160px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px 12px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
}
.panel-title { font-size: 14px; font-weight: 600; color: #303133; margin-bottom: 14px; padding-bottom: 8px; border-bottom: 1px solid #ebeef5; }
.palette-list { display: flex; flex-direction: column; gap: 8px; flex: 1; }
.palette-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid #ebeef5;
  border-left: 3px solid;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
}
.palette-item:hover { background: #FFF7ED; border-color: #FDBA74; transform: translateX(2px); }
.palette-icon { font-size: 16px; flex-shrink: 0; }
.palette-label { font-size: 13px; color: #303133; }
.palette-hint { font-size: 11px; color: #c0c4cc; text-align: center; margin-top: 12px; }

/* Canvas */
.canvas-panel {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  overflow: auto;
  position: relative;
}
.canvas-area {
  position: relative;
  min-width: 100%;
  min-height: 600px;
  background-image:
    radial-gradient(circle, #dcdfe6 1px, transparent 1px);
  background-size: 20px 20px;
}

.connections-svg {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
  z-index: 1;
}

.canvas-node {
  position: absolute;
  width: 180px;
  min-height: 50px;
  border: 2px solid;
  border-radius: 10px;
  padding: 8px 12px;
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: grab;
  z-index: 2;
  transition: box-shadow 0.2s;
  user-select: none;
}
.canvas-node:hover { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1); }
.canvas-node.selected { box-shadow: 0 0 0 3px rgba(64, 158, 255, 0.3); }
.node-icon { font-size: 20px; flex-shrink: 0; }
.node-info { flex: 1; min-width: 0; }
.node-label { font-size: 13px; font-weight: 600; color: #303133; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.node-type-tag { font-size: 11px; color: #909399; margin-top: 2px; }
.node-delete {
  position: absolute;
  top: -8px;
  right: -8px;
  width: 20px;
  height: 20px;
  background: #F56C6C;
  color: #fff;
  border-radius: 50%;
  display: none;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 12px;
  z-index: 3;
}
.canvas-node:hover .node-delete { display: flex; }

.canvas-empty {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  color: #c0c4cc;
}
.canvas-empty p { margin-top: 8px; font-size: 14px; }

/* Properties */
.properties-panel {
  width: 260px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px;
  flex-shrink: 0;
  overflow-y: auto;
  max-height: 640px;
}
.prop-form { margin-top: 8px; }
.prop-form :deep(.el-form-item) { margin-bottom: 14px; }
.prop-form :deep(.el-form-item__label) { font-size: 12px; padding-bottom: 4px; }

.prop-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #c0c4cc;
}
.prop-empty p { margin-top: 8px; font-size: 13px; }
</style>
