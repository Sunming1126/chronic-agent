<template>
  <div
    v-if="!aiChatStore.isSplitMode"
    class="voice-fab"
    :class="{ active: vaStore.isCalling }"
    @click="handleClick"
  >
    <el-icon :size="26">
      <PhoneFilled v-if="vaStore.isCalling" />
      <Microphone v-else />
    </el-icon>
  </div>
</template>

<script setup lang="ts">
import { Microphone, PhoneFilled } from '@element-plus/icons-vue'
import { useVoiceAssistantStore } from '@/stores/voiceAssistant'
import { useAiChatStore } from '@/stores/aiChat'

const vaStore = useVoiceAssistantStore()
const aiChatStore = useAiChatStore()

function handleClick() {
  if (vaStore.isCalling) {
    // 挂断 — Overlay 会 watch close 然后清理
    vaStore.close()
  } else {
    // 发起通话 — Overlay watch pendingOpen 自动启动
    vaStore.requestCall()
  }
}
</script>

<style scoped>
.voice-fab {
  position: fixed;
  left: 20px;
  bottom: 40px;
  z-index: 9999;
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: linear-gradient(135deg, #67c23a, #42b883);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(103, 194, 58, 0.4);
  transition: transform 0.25s, box-shadow 0.25s, background 0.3s;
  user-select: none;
}
.voice-fab:hover {
  transform: scale(1.12);
  box-shadow: 0 6px 24px rgba(103, 194, 58, 0.55);
}
.voice-fab.active {
  background: linear-gradient(135deg, #f56c6c, #e74c3c);
  box-shadow: 0 4px 16px rgba(245, 108, 108, 0.4);
  animation: pulse-fab 1.5s ease-in-out infinite;
}
.voice-fab.active .el-icon {
  transform: rotate(135deg);
}
@keyframes pulse-fab {
  0%, 100% { box-shadow: 0 4px 16px rgba(245, 108, 108, 0.4); }
  50% { box-shadow: 0 4px 28px rgba(245, 108, 108, 0.7); }
}
</style>
