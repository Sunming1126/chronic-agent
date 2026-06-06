<template>
  <div v-if="navigation" class="nav-card" @click="handleNavigate">
    <div class="nav-card__icon">
      <el-icon :size="20"><Position /></el-icon>
    </div>
    <div class="nav-card__content">
      <div class="nav-card__title">{{ navigation.title }}</div>
      <div class="nav-card__reason">{{ navigation.reason }}</div>
    </div>
    <el-icon class="nav-card__arrow" :size="16"><ArrowRight /></el-icon>
  </div>
  <div v-if="navigation?.suggestions?.length" class="nav-suggestions">
    <span class="nav-suggestions__label">下一步：</span>
    <el-button
      v-for="(sug, idx) in navigation.suggestions"
      :key="idx"
      size="small"
      round
      @click.stop="$emit('suggestion', sug)"
    >
      {{ sug.label }}
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { Position, ArrowRight } from '@element-plus/icons-vue'
import type { NavigationAction } from '@/stores/aiChat'
import { useNavigation } from '@/composables/useNavigation'

const props = defineProps<{
  navigation: NavigationAction | undefined
}>()

defineEmits<{
  suggestion: [sug: any]
}>()

const { handleAgentNavigation } = useNavigation()

function handleNavigate() {
  if (props.navigation) {
    handleAgentNavigation(props.navigation)
  }
}
</script>

<style scoped>
.nav-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  margin-top: 6px;
  background: linear-gradient(135deg, #FFF7ED, #FFF7ED);
  border: 1px solid #FDBA74;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}
.nav-card:hover {
  background: linear-gradient(135deg, #FFEDD5, #c6e2ff);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.2);
}
.nav-card__icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #F97316;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.nav-card__content {
  flex: 1;
  min-width: 0;
}
.nav-card__title {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}
.nav-card__reason {
  font-size: 11px;
  color: #909399;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.nav-card__arrow {
  color: #F97316;
  flex-shrink: 0;
}
.nav-suggestions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
  padding: 8px 12px;
  background: #f0f9eb;
  border-radius: 8px;
}
.nav-suggestions__label {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}
.nav-suggestions .el-button {
  font-size: 12px;
}
</style>
