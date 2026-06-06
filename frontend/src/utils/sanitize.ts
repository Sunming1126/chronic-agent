/**
 * HTML 内容消毒工具 — 基于 DOMPurify
 * 所有 v-html 绑定都应通过此模块处理
 */
import DOMPurify from 'dompurify'

/** 默认白名单配置 */
const DEFAULT_CONFIG: DOMPurify.Config = {
  ALLOWED_TAGS: [
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'p', 'br', 'hr', 'blockquote', 'pre', 'code',
    'ul', 'ol', 'li',
    'a', 'strong', 'em', 'b', 'i', 'u', 's', 'mark', 'small', 'sub', 'sup',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
    'img', 'figure', 'figcaption',
    'div', 'span',
  ],
  ALLOWED_ATTR: [
    'href', 'target', 'rel', 'src', 'alt', 'title',
    'class', 'style', 'width', 'height',
    'colspan', 'rowspan',
  ],
  ALLOW_DATA_ATTR: false,
  ADD_ATTR: ['target'],
}

/**
 * 清洗 HTML 字符串，移除潜在的 XSS 攻击向量
 * @param dirty 未经信任的 HTML 内容
 * @param config 可选的 DOMPurify 配置覆盖
 */
export function sanitizeHtml(dirty: string, config?: DOMPurify.Config): string {
  if (!dirty) return ''
  return DOMPurify.sanitize(dirty, { ...DEFAULT_CONFIG, ...config }) as string
}

/**
 * 纯文本转义（不允许任何 HTML 标签）
 */
export function escapeHtml(text: string): string {
  if (!text) return ''
  return DOMPurify.sanitize(text, { ALLOWED_TAGS: [], ALLOWED_ATTR: [] }) as string
}

export default sanitizeHtml
