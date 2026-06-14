<template>
  <div class="login-page">
    <!-- 左侧品牌展示区 -->
    <div class="hero-section">
      <!-- 渐变光球装饰 -->
      <div class="blob blob-1"></div>
      <div class="blob blob-2"></div>
      <div class="blob blob-3"></div>
      <div class="blob blob-4"></div>
      <div class="blob blob-5"></div>

      <!-- 毛玻璃内容面板 -->
      <div class="hero-content">
        <div class="hero-badge">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E8590C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <path d="M9 12l2 2 4-4"/>
          </svg>
          <span>AI 驱动的智慧健康管理</span>
        </div>

        <h1 class="hero-title">慢病</h1>
        <p class="hero-subtitle">慢病健康管理 · 智能随访 · 精准干预</p>
        <p class="hero-desc">
          融合人工智能与专业医疗知识，为慢病患者提供全生命周期的健康管理服务。实时监测、智能预警、个性化干预方案，让健康管理更高效、更精准。
        </p>

        <div class="hero-stats">
          <div class="stat-item">
            <span class="stat-num">50,000+</span>
            <span class="stat-label">服务患者</span>
          </div>
          <div class="stat-item">
            <span class="stat-num">98.6%</span>
            <span class="stat-label">随访完成率</span>
          </div>
          <div class="stat-item">
            <span class="stat-num">200+</span>
            <span class="stat-label">合作机构</span>
          </div>
        </div>
      </div>

      <!-- 浮动毛玻璃标签 -->
      <div class="float-tag float-tag-1">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#F97316" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2a8 8 0 0 1 8 8c0 6-8 12-8 12S4 16 4 10a8 8 0 0 1 8-8z"/>
          <circle cx="12" cy="10" r="3"/>
        </svg>
        <span>AI 智能分析</span>
      </div>
      <div class="float-tag float-tag-2">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#A855F7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
        </svg>
        <span>实时监测</span>
      </div>
      <div class="float-tag float-tag-3">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#E8590C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
        </svg>
        <span>数据安全</span>
      </div>
    </div>

    <!-- 右侧登录表单区 -->
    <div class="form-section">
      <div class="form-card">
        <!-- Logo -->
        <div class="form-logo">
          <div class="logo-icon">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M19.5 12.572l-7.5 7.428l-7.5-7.428A5 5 0 1 1 12 6.006a5 5 0 1 1 7.5 6.572"/>
            </svg>
          </div>
          <span class="logo-text">慢病</span>
        </div>

        <!-- 欢迎文字 -->
        <div class="form-welcome">
          <h2>欢迎回来</h2>
          <p>登录您的账户以继续</p>
        </div>

        <!-- 登录表单 -->
        <el-form ref="formRef" :model="form" :rules="rules" @keyup.enter="handleLogin" class="login-form" size="large">
          <div class="field-group">
            <label class="field-label">用户名 / 手机号</label>
            <el-form-item prop="username">
              <el-input
                v-model="form.username"
                placeholder="请输入用户名或手机号"
                :prefix-icon="User"
              />
            </el-form-item>
          </div>

          <div class="field-group">
            <label class="field-label">密码</label>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                placeholder="请输入密码"
                :prefix-icon="Lock"
                type="password"
                show-password
              />
            </el-form-item>
          </div>

          <div class="form-options">
            <el-checkbox v-model="rememberMe">记住我</el-checkbox>
          </div>

          <el-form-item>
            <button type="button" class="login-btn" :disabled="loading" @click="handleLogin">
              <svg v-if="!loading" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>
                <polyline points="10 17 15 12 10 7"/>
                <line x1="15" y1="12" x2="3" y2="12"/>
              </svg>
              <span class="loading-spinner" v-if="loading"></span>
              <span>{{ loading ? '登录中...' : '登 录' }}</span>
            </button>
          </el-form-item>
        </el-form>

        <!-- 分割线 -->
        <div class="login-divider">
          <span>演示账号</span>
        </div>

        <!-- 演示账号 -->
        <div class="demo-accounts">
          <div class="demo-account" @click="fillAccount('admin', 'admin123')">
            <div class="demo-avatar admin-avatar">
              <el-icon><UserFilled /></el-icon>
            </div>
            <div>
              <div class="demo-role">管理员</div>
              <div class="demo-info">admin / admin123</div>
            </div>
          </div>
          <div class="demo-account" @click="fillAccount('doctor', 'doctor123')">
            <div class="demo-avatar doctor-avatar">
              <el-icon><User /></el-icon>
            </div>
            <div>
              <div class="demo-role">医生</div>
              <div class="demo-info">doctor / doctor123</div>
            </div>
          </div>
        </div>
      </div>

      <div class="form-footer">
        &copy; 2026copy; 2025-2026 慢性病智能管理平台. All rights reserved.
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, UserFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref()
const loading = ref(false)
const rememberMe = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const fillAccount = (username: string, password: string) => {
  form.username = username
  form.password = password
}

const handleLogin = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await authStore.login(form.username, form.password)
    ElMessage.success('登录成功')
    await router.push('/')
  } catch (e: any) {
    console.error('[Login] 登录流程异常:', e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  overflow: hidden;
}

/* ===== 左侧品牌区 ===== */
.hero-section {
  flex: 0 0 60%;
  position: relative;
  overflow: hidden;
  background: linear-gradient(150deg, #FFF5EE 0%, #F0E6FF 40%, #E8F0FE 70%, #FFF0F5 100%);
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 渐变光球 */
.blob {
  position: absolute;
  border-radius: 50%;
  filter: blur(0px);
  pointer-events: none;
}

.blob-1 {
  width: 450px; height: 450px;
  top: -120px; left: -150px;
  background: radial-gradient(circle, #FF9A6C 0%, transparent 70%);
  opacity: 0.35;
  animation: blobFloat 20s ease-in-out infinite;
}

.blob-2 {
  width: 400px; height: 400px;
  bottom: -100px; right: -60px;
  background: radial-gradient(circle, #C084FC 0%, transparent 70%);
  opacity: 0.3;
  animation: blobFloat 25s ease-in-out infinite reverse;
}

.blob-3 {
  width: 280px; height: 280px;
  top: 20px; right: 40px;
  background: radial-gradient(circle, #FB923C 0%, transparent 70%);
  opacity: 0.25;
  animation: blobFloat 18s ease-in-out infinite 3s;
}

.blob-4 {
  width: 300px; height: 300px;
  top: -80px; left: 35%;
  background: radial-gradient(circle, #F472B6 0%, transparent 70%);
  opacity: 0.2;
  animation: blobFloat 22s ease-in-out infinite 5s;
}

.blob-5 {
  width: 200px; height: 200px;
  bottom: 80px; left: 100px;
  background: radial-gradient(circle, #A78BFA 0%, transparent 70%);
  opacity: 0.25;
  animation: blobFloat 15s ease-in-out infinite 2s;
}

@keyframes blobFloat {
  0%, 100% { transform: translate(0, 0) scale(1); }
  33% { transform: translate(30px, -20px) scale(1.05); }
  66% { transform: translate(-20px, 15px) scale(0.95); }
}

/* 毛玻璃内容面板 */
.hero-content {
  position: relative;
  z-index: 2;
  max-width: 560px;
  padding: 44px 48px;
  background: rgba(255, 255, 255, 0.55);
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.06);
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 16px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(255, 255, 255, 0.9);
  margin-bottom: 24px;
}

.hero-badge span {
  font-size: 13px;
  font-weight: 500;
  color: #6B4C3B;
}

.hero-title {
  font-size: 48px;
  font-weight: 700;
  color: #2D1B4E;
  margin: 0 0 12px;
  letter-spacing: -0.5px;
}

.hero-subtitle {
  font-size: 20px;
  color: #5B4A6A;
  margin: 0 0 20px;
  letter-spacing: 2px;
}

.hero-desc {
  font-size: 14px;
  color: #7A6B8A;
  line-height: 1.8;
  margin: 0 0 32px;
}

.hero-stats {
  display: flex;
  gap: 48px;
}

.stat-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-num {
  font-size: 26px;
  font-weight: 700;
  color: #E8590C;
}

.stat-label {
  font-size: 13px;
  color: #8A7B9A;
}

/* 浮动毛玻璃标签 */
.float-tag {
  position: absolute;
  z-index: 3;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.65);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.85);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.05);
  font-size: 13px;
  font-weight: 500;
  color: #5B4060;
}

.float-tag-1 {
  top: 12%; right: 8%;
  animation: tagFloat 6s ease-in-out infinite;
}

.float-tag-2 {
  bottom: 18%; right: 5%;
  animation: tagFloat 7s ease-in-out infinite 1.5s;
}

.float-tag-3 {
  bottom: 10%; left: 5%;
  animation: tagFloat 5s ease-in-out infinite 3s;
}

@keyframes tagFloat {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

/* ===== 右侧表单区 ===== */
.form-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: linear-gradient(180deg, #FFFFFF 0%, #FFF5F0 50%, #FFF0EB 100%);
  position: relative;
}

.form-card {
  width: 100%;
  max-width: 400px;
  padding: 36px;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  box-shadow: 0 4px 24px rgba(249, 115, 22, 0.06);
}

/* Logo */
.form-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 28px;
}

.logo-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: linear-gradient(135deg, #F97316, #E8590C);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 3px 12px rgba(249, 115, 22, 0.3);
}

.logo-text {
  font-size: 20px;
  font-weight: 700;
  color: #2D1B4E;
}

/* 欢迎文字 */
.form-welcome {
  margin-bottom: 28px;
}

.form-welcome h2 {
  font-size: 26px;
  font-weight: 700;
  color: #2D1B4E;
  margin: 0 0 6px;
}

.form-welcome p {
  font-size: 14px;
  color: #8A7B9A;
  margin: 0;
}

/* 字段标签 */
.field-group {
  margin-bottom: 4px;
}

.field-label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: #5B4A6A;
  margin-bottom: 6px;
}

/* 表单输入框覆盖 */
.login-form :deep(.el-input__wrapper) {
  border-radius: 10px;
  padding: 4px 14px;
  background: #FFFFFF;
  box-shadow: none;
  border: 1px solid #E8E0F0;
  transition: all 0.25s ease;
}

.login-form :deep(.el-input__wrapper:hover) {
  border-color: #D4C8E8;
}

.login-form :deep(.el-input__wrapper.is-focus) {
  border-color: #F97316;
  box-shadow: 0 0 0 3px rgba(249, 115, 22, 0.1);
}

.login-form :deep(.el-input__inner) {
  color: #2D1B4E;
  font-size: 14px;
}

.login-form :deep(.el-input__inner::placeholder) {
  color: #C4B8D4;
}

.login-form :deep(.el-input__prefix .el-icon) {
  color: #8A7B9A;
  font-size: 16px;
}

.login-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.login-form :deep(.el-form-item__error) {
  color: #DC2626;
}

/* 记住我 */
.form-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.form-options :deep(.el-checkbox__label) {
  color: #5B4A6A;
  font-size: 13px;
}

.form-options :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background-color: #F97316;
  border-color: #F97316;
}

/* 登录按钮 */
.login-btn {
  width: 100%;
  height: 48px;
  border: none;
  border-radius: 10px;
  background: linear-gradient(90deg, #F97316, #E8590C);
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 4px 16px rgba(249, 115, 22, 0.35);
}

.login-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 24px rgba(249, 115, 22, 0.45);
}

.login-btn:active:not(:disabled) {
  transform: translateY(0);
}

.login-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.loading-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* 分割线 */
.login-divider {
  display: flex;
  align-items: center;
  margin: 24px 0 18px;
  color: #C4B8D4;
  font-size: 12px;
}

.login-divider::before,
.login-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #E8E0F0;
}

.login-divider span {
  padding: 0 14px;
  white-space: nowrap;
}

/* 演示账号 */
.demo-accounts {
  display: flex;
  gap: 12px;
}

.demo-account {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #FFFFFF;
  border: 1px solid #E8E0F0;
  cursor: pointer;
  transition: all 0.25s ease;
}

.demo-account:hover {
  border-color: #F97316;
  background: #FFF7ED;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.1);
}

.demo-avatar {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.admin-avatar {
  background: linear-gradient(135deg, #F97316, #FDBA74);
}

.doctor-avatar {
  background: linear-gradient(135deg, #A855F7, #C084FC);
}

.demo-avatar .el-icon {
  font-size: 18px;
  color: #fff;
}

.demo-role {
  font-size: 13px;
  font-weight: 600;
  color: #2D1B4E;
  line-height: 1.4;
}

.demo-info {
  font-size: 11px;
  color: #8A7B9A;
}

/* 底部 */
.form-footer {
  position: absolute;
  bottom: 24px;
  font-size: 11px;
  color: #C4B8D4;
}

/* ===== 响应式 ===== */
@media (max-width: 1024px) {
  .hero-section {
    display: none;
  }

  .form-section {
    background: linear-gradient(150deg, #FFF5EE 0%, #F0E6FF 40%, #E8F0FE 70%, #FFF0F5 100%);
  }
}

@media (max-width: 480px) {
  .form-card {
    padding: 28px 20px;
  }

  .form-section {
    padding: 20px;
  }
}
</style>
