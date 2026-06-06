<template>
  <div class="ai-chat-panel">
    <!-- Header -->
    <div class="panel-header">
      <span class="panel-title">AI助手</span>
      <div class="panel-actions">
        <el-tooltip content="新建对话" placement="top">
          <el-icon class="action-icon" @click="createNewSession"><Plus /></el-icon>
        </el-tooltip>
        <el-tooltip content="全屏模式" placement="top">
          <el-icon class="action-icon" @click="goFullscreen"><FullScreen /></el-icon>
        </el-tooltip>
        <el-tooltip content="关闭分屏" placement="top">
          <el-icon class="action-icon" @click="aiChatStore.exitSplitMode()"><Close /></el-icon>
        </el-tooltip>
      </div>
    </div>

    <!-- Messages -->
    <div class="panel-messages" ref="messagesContainer">
      <div v-if="messages.length === 0" class="panel-empty">
        <el-icon :size="48" color="#c0c4cc"><ChatDotRound /></el-icon>
        <p>有什么可以帮您的？</p>
      </div>

      <div
        v-for="(msg, index) in messages"
        :key="index"
        :class="['panel-msg', msg.role]"
      >
        <div :class="['panel-msg-avatar', { proactive: msg.isProactive }]">
          <el-icon v-if="msg.role === 'user'" :size="18"><User /></el-icon>
          <el-icon v-else :size="18"><ChatDotRound /></el-icon>
        </div>
        <div class="panel-msg-content">
          <div class="panel-msg-text" v-html="formatMessage(msg.content)"></div>
          <div v-if="msg.tool_calls && msg.tool_calls.length > 0" class="panel-tool-calls">
            <el-tag v-for="(tool, idx) in msg.tool_calls" :key="idx" size="small" type="info">
              {{ tool.tool }}
            </el-tag>
          </div>
          <!-- Navigation card -->
          <NavigationCard
            :navigation="msg.navigation"
            @suggestion="handleSuggestion"
          />
          <div class="panel-msg-time">{{ msg.time }}</div>
        </div>
      </div>

      <!-- Typing indicator -->
      <div v-if="loading" class="panel-msg assistant">
        <div class="panel-msg-avatar">
          <el-icon :size="18"><ChatDotRound /></el-icon>
        </div>
        <div class="panel-msg-content">
          <div class="panel-typing">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>
    </div>

    <!-- Input area -->
    <div class="panel-input">
      <el-input
        ref="inputRef"
        v-model="inputMessage"
        type="textarea"
        :rows="2"
        placeholder="输入您的问题..."
        @keydown.enter.exact.prevent="() => handleSend()"
        :disabled="loading"
        resize="none"
      />
      <el-button
        class="send-btn"
        type="primary"
        :icon="Promotion"
        :loading="loading"
        @click="() => handleSend()"
        circle
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ChatDotRound, User, Plus, FullScreen, Close, Promotion } from '@element-plus/icons-vue'
import { useAiChatStore } from '@/stores/aiChat'
import { useAiChat } from '@/composables/useAiChat'
import NavigationCard from './NavigationCard.vue'

const aiChatStore = useAiChatStore()
const messagesContainer = ref<HTMLElement>()
const inputRef = ref()

const {
  messages, inputMessage, loading,
  formatMessage, scrollToBottom, handleSend,
  loadHistory, createNewSession,
  handleSuggestion, handleNavigate, goFullscreen,
} = useAiChat(messagesContainer)

onMounted(() => {
  if (messages.value.length === 0) loadHistory()
  scrollToBottom()
})
</script>

<style scoped>
.ai-chat-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #fff;
}

/* Header */
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: linear-gradient(135deg, #F97316, #2b7de9);
  color: #fff;
  flex-shrink: 0;
}
.panel-title {
  font-size: 15px;
  font-weight: 600;
}
.panel-actions {
  display: flex;
  gap: 12px;
}
.action-icon {
  cursor: pointer;
  font-size: 18px;
  opacity: 0.85;
  transition: opacity 0.2s;
}
.action-icon:hover {
  opacity: 1;
}

/* Messages area */
.panel-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #f5f7fa;
  min-height: 0;
}
.panel-messages::-webkit-scrollbar { width: 6px; }
.panel-messages::-webkit-scrollbar-thumb { background: #c0c4cc; border-radius: 3px; }

.panel-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  gap: 12px;
}
.panel-empty p {
  font-size: 14px;
}

/* Message bubble */
.panel-msg {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}
.panel-msg.user {
  flex-direction: row-reverse;
}
.panel-msg-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #F97316;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.panel-msg.user .panel-msg-avatar {
  background: #67c23a;
}
.panel-msg-avatar.proactive {
  background: linear-gradient(135deg, #e6a23c, #f39c12);
}
.panel-msg-content {
  max-width: 80%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.panel-msg.user .panel-msg-content {
  align-items: flex-end;
}
.panel-msg-text {
  background: #fff;
  padding: 10px 14px;
  border-radius: 10px;
  line-height: 1.6;
  font-size: 13px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  word-wrap: break-word;
  word-break: break-word;
  white-space: pre-wrap;
}
.panel-msg.user .panel-msg-text {
  background: #F97316;
  color: #fff;
}
.panel-msg-time {
  font-size: 11px;
  color: #b0b3b8;
  padding: 0 4px;
}
.panel-tool-calls {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

/* Typing indicator */
.panel-typing {
  display: flex;
  gap: 4px;
  padding: 10px 14px;
  background: #fff;
  border-radius: 10px;
}
.panel-typing span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #F97316;
  animation: panel-typing 1.4s infinite;
}
.panel-typing span:nth-child(2) { animation-delay: 0.2s; }
.panel-typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes panel-typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}

/* Input area */
.panel-input {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px;
  border-top: 1px solid #ebeef5;
  background: #fff;
  flex-shrink: 0;
}
.panel-input :deep(.el-textarea__inner) {
  border-radius: 10px;
  font-size: 13px;
}
.send-btn {
  flex-shrink: 0;
}
</style>
