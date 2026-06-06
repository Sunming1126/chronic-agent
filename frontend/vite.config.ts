import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    host: '0.0.0.0',  // 监听所有网络接口，允许通过IP访问
    port: 9173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:9001',
        changeOrigin: true
      },
      '/ws': {
        target: 'ws://127.0.0.1:9001',
        ws: true
      }
    }
  }
})
