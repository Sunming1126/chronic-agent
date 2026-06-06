<template>
  <div class="tag-selector">
    <!-- Selected Tags -->
    <div class="selected-tags" v-if="selectedTags.length > 0">
      <el-tag
        v-for="tag in selectedTags"
        :key="tag.id"
        :color="tag.color"
        closable
        :style="{ color: getTextColor(tag.color) }"
        class="sel-tag"
        @close="removeTag(tag.id)"
      >
        {{ tag.name }}
      </el-tag>
    </div>

    <!-- Trigger -->
    <el-popover
      :width="320"
      trigger="click"
      placement="bottom-start"
      :teleported="true"
    >
      <template #reference>
        <el-button
          class="add-trigger"
          :class="{ 'has-selection': selectedTags.length > 0 }"
        >
          <el-icon><Plus /></el-icon>
          {{ selectedTags.length > 0 ? '修改标签' : (placeholder || '选择标签') }}
        </el-button>
      </template>

      <!-- Popover Content -->
      <div class="popover-body">
        <el-input
          v-model="searchText"
          placeholder="搜索标签..."
          clearable
          size="small"
          style="margin-bottom: 10px;"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>

        <div class="tag-grid" v-loading="loadingTags">
          <div
            v-for="tag in filteredTags"
            :key="tag.id"
            class="tag-option"
            :class="{ active: isSelected(tag.id) }"
            @click="toggleTag(tag.id)"
          >
            <span
              class="tag-dot"
              :style="{ background: tag.color || '#F97316' }"
            ></span>
            <span class="tag-name">{{ tag.name }}</span>
            <el-icon v-if="isSelected(tag.id)" class="tag-check"><Check /></el-icon>
          </div>
          <div v-if="filteredTags.length === 0 && !loadingTags" class="tag-empty">
            暂无匹配标签
          </div>
        </div>
      </div>
    </el-popover>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Plus, Search, Check } from '@element-plus/icons-vue'
import axios from 'axios'

const http = axios.create({ baseURL: '', timeout: 30000 })
http.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

interface TagItem {
  id: number
  name: string
  color: string
}

const props = defineProps<{
  modelValue: number[]
  placeholder?: string
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: number[]): void
}>()

const allTags = ref<TagItem[]>([])
const loadingTags = ref(false)
const searchText = ref('')

// --- Computed ---
const selectedTags = computed(() =>
  allTags.value.filter(t => props.modelValue.includes(t.id))
)

const filteredTags = computed(() => {
  if (!searchText.value) return allTags.value
  const kw = searchText.value.toLowerCase()
  return allTags.value.filter(t => t.name.toLowerCase().includes(kw))
})

// --- Helpers ---
const isSelected = (id: number) => props.modelValue.includes(id)

const getTextColor = (bgColor: string) => {
  if (!bgColor) return '#fff'
  const hex = bgColor.replace('#', '')
  const r = parseInt(hex.substring(0, 2), 16)
  const g = parseInt(hex.substring(2, 4), 16)
  const b = parseInt(hex.substring(4, 6), 16)
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
  return luminance > 0.6 ? '#303133' : '#ffffff'
}

// --- Actions ---
const toggleTag = (id: number) => {
  const current = [...props.modelValue]
  const idx = current.indexOf(id)
  if (idx >= 0) {
    current.splice(idx, 1)
  } else {
    current.push(id)
  }
  emit('update:modelValue', current)
}

const removeTag = (id: number) => {
  emit('update:modelValue', props.modelValue.filter(v => v !== id))
}

// --- Load Tags ---
const loadTags = async () => {
  loadingTags.value = true
  try {
    const res = await http.get('/api/tags')
    allTags.value = res.data?.items || res.data || []
  } catch {
    allTags.value = [
      { id: 1, name: '高危', color: '#F56C6C' },
      { id: 2, name: '糖尿病', color: '#E6A23C' },
      { id: 3, name: '高血压', color: '#F97316' },
      { id: 4, name: '老年患者', color: '#909399' },
      { id: 5, name: '新入组', color: '#67C23A' },
      { id: 6, name: '待随访', color: '#b37feb' },
      { id: 7, name: '用药提醒', color: '#ff85c0' },
      { id: 8, name: '重点关注', color: '#ff7a45' },
    ]
  } finally {
    loadingTags.value = false
  }
}

onMounted(() => loadTags())
</script>

<style scoped>
.tag-selector { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.selected-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.sel-tag { border: none; font-size: 12px; }

.add-trigger {
  border-style: dashed;
  color: #909399;
  font-size: 13px;
}
.add-trigger.has-selection { border-style: solid; }

.popover-body { max-height: 320px; overflow-y: auto; }

.tag-grid { display: flex; flex-direction: column; gap: 4px; }

.tag-option {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s;
}
.tag-option:hover { background: #f5f7fa; }
.tag-option.active { background: #FFF7ED; }

.tag-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.tag-name { flex: 1; font-size: 13px; color: #303133; }
.tag-check { color: #F97316; font-size: 14px; flex-shrink: 0; }

.tag-empty { text-align: center; padding: 16px 0; color: #c0c4cc; font-size: 13px; }
</style>
