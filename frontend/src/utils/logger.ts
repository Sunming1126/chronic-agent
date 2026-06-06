/**
 * 前端统一日志工具
 * - 所有级别输出到浏览器控制台（F12 可看）
 * - warn / error 自动上报到后端 /api/log/client，写入 backend/logs/frontend.log
 */

const MAX_BUFFER = 20           // 攒够 N 条批量上报
const FLUSH_INTERVAL = 5_000    // 或每 5 秒刷一次

interface LogEntry {
  ts: string
  level: string
  tag: string
  msg: string
}

const buffer: LogEntry[] = []
let timer: ReturnType<typeof setInterval> | null = null

function now() {
  return new Date().toLocaleTimeString('zh-CN', { hour12: false })
}

function flush() {
  if (buffer.length === 0) return
  const batch = buffer.splice(0)
  const token = localStorage.getItem('token')
  fetch('/api/log/client', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ entries: batch }),
  }).catch(() => {
    // 上报失败静默忽略，不影响正常使用
  })
}

function enqueue(level: string, tag: string, msg: string) {
  buffer.push({ ts: new Date().toISOString(), level, tag, msg })
  if (buffer.length >= MAX_BUFFER) flush()
}

// 启动定时刷新
if (typeof window !== 'undefined') {
  timer = setInterval(flush, FLUSH_INTERVAL)
  window.addEventListener('beforeunload', flush)
}

/**
 * 创建带 tag 前缀的日志实例
 * ```ts
 * const log = createLogger('AiChat')
 * log.info('发送消息', userMessage)    // [AiChat] 发送消息 xxx
 * log.error('请求失败', err)           // [AiChat] 请求失败 xxx  → 同时上报后端
 * ```
 */
export function createLogger(tag: string) {
  const prefix = `[${tag}]`

  return {
    debug(...args: any[]) {
      console.debug(prefix, ...args)
    },
    info(...args: any[]) {
      console.log(prefix, ...args)
    },
    warn(...args: any[]) {
      console.warn(prefix, ...args)
      enqueue('WARN', tag, args.map(a => (typeof a === 'object' ? JSON.stringify(a) : String(a))).join(' '))
    },
    error(...args: any[]) {
      console.error(prefix, ...args)
      enqueue('ERROR', tag, args.map(a => (typeof a === 'object' ? JSON.stringify(a) : String(a))).join(' '))
    },
  }
}

export default createLogger
