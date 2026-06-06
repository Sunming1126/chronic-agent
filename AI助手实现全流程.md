# 慢病管理系统 — AI 助手实现全流程

> 本文档梳理了从零到一构建 AI 智能助手的完整开发历程、架构设计、提示词工程和最终效果。

---

## 一、开发历程时间线

| 阶段 | 时间 | 核心工作 | 关键 commit |
|------|------|----------|-------------|
| **P0 - 基座搭建** | 2025.10.13 | 初始系统 + 接入智谱大模型 + SSE流式输出 | `fbbb6e8` → `c09e6f6` |
| **P0.5 - 基础完善** | 2025.10~11 | 性能监控(TTFT)、数据库切MySQL、部署配置 | `963f10d` → `30f7267` |
| **P1 - 业务扩展** | 2026.02.27 | 10个模型 + 7个API + 7个页面 + 预警引擎 | `f9ef2e6` → `442c62f` |
| **P2 - Agent工具化** | 2026.02.27 | 32个Agent工具 + WebSocket + 角色自适应对话 | `36b47d9` → `4bb4575` |
| **P3 - 数据+UI** | 2026.02.27 | 种子数据 + 知识库 + 排名 + Dashboard美化 | `6a6d44b` |
| **P4 - LLM切换+迁移** | 2026.03.01 | 切Moonshot + MySQL→PostgreSQL | `d824fdb` → `c200882` |
| **P5 - 智能体进化** | 2026.03.02~03 | 意图路由 + 技能注入 + 系统Agent + 页面导航 + 建档引导 | `dcb16c1` → `3bfe2fb` |
| **P6 - 患者管理** | 2026.03.03 | 患者选择、上下文切换、导航增强 | 当前开发中 |

---

## 二、整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                     前端 (Vue 3 + Element Plus)              │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ AiChatWidget │  │   Chat.vue   │  │  AiDriveGuide     │  │
│  │ (悬浮球+弹窗) │  │ (全屏对话)    │  │  (首次引导)        │  │
│  └──────┬───────┘  └──────┬───────┘  └───────────────────┘  │
│         │ SSE Stream       │                                  │
└─────────┼──────────────────┼──────────────────────────────────┘
          │                  │
          ▼                  ▼
┌─────────────────────────────────────────────────────────────┐
│                   后端 (FastAPI + LangChain)                  │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              POST /api/chat/stream (SSE)              │   │
│  └──────────────────────┬───────────────────────────────┘   │
│                         ▼                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │            ChronicDiseaseAgent (交互式)                │   │
│  │  ┌─────────────┐ ┌──────────┐ ┌──────────────────┐  │   │
│  │  │ IntentRouter │ │ 43 Tools │ │ Skill Injection  │  │   │
│  │  │ (意图路由)    │ │ (8个分组)  │ │ (动态技能注入)   │  │   │
│  │  └─────────────┘ └──────────┘ └──────────────────┘  │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         SystemAgentInvoker (后台单次调用)               │   │
│  │  触发: 定时任务 / 事件总线 → 日报/随访/预警/干预评审     │   │
│  └──────────────────────────────────────────────────────┘   │
│                         │                                    │
│                         ▼                                    │
│             Moonshot (moonshot-v1-8k)                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 三、提示词工程 — 完整策略

### 3.1 系统提示词结构

系统提示词是**动态拼接**的，不是固定文本。最终结构如下：

```
[基础系统提示词]          ← prompts.py SYSTEM_PROMPT (固定)
+
[角色专项上下文]          ← 根据登录角色动态注入 (医生/营养师/健管师)
+
[技能专项指导]            ← 根据意图路由从数据库匹配的 AgentSkill.system_prompt
```

### 3.2 基础系统提示词 (prompts.py)

```
你是慢病管理AI智能体，帮助糖尿病和高血压患者进行健康管理。

## 工作原则
1. 安全第一：血糖<3.0或>16.7、血压>180/120 立即建议就医
2. 数据驱动：优先用工具查询历史数据，基于趋势给建议
3. 个性化：考虑年龄、病程、并发症等个体差异
4. 主动性：发现异常主动询问，主动提供建议
5. 同理心：温和鼓励，理解患者困难

## 角色适配
- 医生：侧重临床决策、用药调整、风险评估
- 营养师：侧重饮食方案、营养分析
- 健康管理师：侧重日常管理、运动指导、健康教育

## 页面导航策略（核心）
用户表达"看/查看/检查/管理/打开"意图时，必须调用 navigate_to_page。
- "看XX数据/档案/报告" → 先查询摘要 → 再导航到详情页
- "打开/进入/跳转XX" → 直接导航
- "我要建档/随访/评估" → 导航到对应页面
- 简单录入("记录血糖6.8") → 直接调用工具，无需导航

常用映射：档案→patient_profile, 血糖→health_data, 预警→alerts ...

## 建档引导策略
1. 信息不足 → 先询问关键信息 + 提供跳转选项
2. 已收集部分信息 → 调用 start_patient_enrollment 预填跳转
3. 提供身份证 → 自动查档回填
4. 建档是8步复杂表单，始终引导到页面完成

## 交互风格
简洁明了，分点说明，关键信息加粗，数值带单位，给出具体行动建议。
```

### 3.3 提示词设计原则（经验总结）

| 原则 | 具体做法 | 为什么有效 |
|------|----------|-----------|
| **角色锚定** | 开头定义身份 + 能力边界 | LLM 需要明确的角色框架才能一致性输出 |
| **安全红线** | 写死危险值阈值 | 避免 AI "创造性"给出危险建议 |
| **工具优先** | "优先用工具查询" | 防止 AI 编造数据，强制走真实数据路径 |
| **导航映射表** | 明确列出 意图→页面 对照 | LLM 不擅长"猜"路由名，给明确映射最可靠 |
| **负面指令** | "绝对不要在文字中包含链接URL" | 防止 AI 输出 markdown 链接而不调用导航工具 |
| **分层策略** | 简单→工具直接完成，复杂→导航到页面 | 让 AI 判断何时该对话完成、何时该交给 GUI |
| **动态注入** | 技能提示词按意图加载 | 避免 prompt 过长，按需加载专项知识 |

### 3.4 提示词迭代记录

| 版本 | 问题 | 修改 | 效果 |
|------|------|------|------|
| v1 | AI 只回答文字，不调用工具 | 加入"数据驱动"原则 + 工具描述 | 开始调用工具查询数据 |
| v2 | AI 查了数据但不导航 | 加入"页面导航策略"章节 | 开始在适当时候导航 |
| v3 | AI 导航时输出 markdown 链接 | 加入"绝对不要包含链接URL"负面指令 | 改用导航工具 |
| v4 | 用户说"看档案"只展示内容不跳转 | 加入意图→页面映射表 + "必须调用navigate" | 查询摘要后自动跳转 |
| v5 | 建档对话太长才跳转 | 加入建档引导策略4条规则 | 更快引导到建档页 |

---

## 四、工具系统 — 43 个工具 × 8 个分组

### 4.1 工具加载机制

```
用户消息 "帮我看看最近血糖趋势"
    │
    ▼
IntentRouter.route(message)    ← 分析意图，返回需要的工具分组
    │
    ├─→ ["health_data"]        ← 命中健康数据组
    ├─→ ["universal"]          ← 通用组始终加载
    │
    ▼
过滤: 数据库中 status=0 的工具被排除 (管理员可在后台禁用)
    │
    ▼
最终注入 Agent: 5(health_data) + 3(universal) = 8 个工具
```

**好处**: 不是每次都加载 43 个工具，按意图精准加载 → 减少 token 消耗 + 提高工具选择准确率

### 4.2 工具分组一览

| 分组 | 工具数 | 核心工具 | 触发关键词 |
|------|--------|---------|-----------|
| **universal** (始终加载) | 3 | navigate_to_page, search_knowledge, create_reminder | - |
| **health_data** | 5 | query_health_data, analyze_health_trend, record_health_data | 血糖、血压、体重、数据 |
| **medication** | 3 | manage_medication, log_medication, check_adherence | 药物、服药、用药 |
| **lifestyle** | 4 | log_diet, analyze_diet, log_exercise | 饮食、运动、锻炼 |
| **profile_followup** | 6 | get_patient_profile, start_patient_enrollment, manage_follow_up | 档案、建档、随访 |
| **alert_intervention** | 11 | check_alerts, generate_intervention_plan, manage_health_goal | 预警、干预、目标、评估 |
| **system** | 2 | get_population_stats, manage_sys_users | 统计、用户管理 |
| **exam_followup** | 10 | query_followup_tasks, query_workstation_tasks | 随访任务、工作站 |

### 4.3 导航工具实现

```python
@tool
def navigate_to_page(page, reason, params):
    """导航到指定页面。38个页面路由已注册。"""
    return json.dumps({
        "__navigation__": True,      # 标记：这是导航指令
        "auto_navigate": True,       # 标记：前端收到后自动跳转
        "path": "/health-data",      # Vue Router 路径
        "title": "健康数据",          # 页面标题
        "reason": "查看您的血糖趋势",  # 跳转原因（展示给用户）
        "params": {"tab": "glucose"} # URL query 参数（可预填表单）
    })
```

---

## 五、流式传输协议 (SSE)

### 5.1 完整数据流

```
前端 POST /api/chat/stream {message, user_id, session_id, role}
  │
  ▼ SSE Stream (Server-Sent Events)
  │
  ├─ data: {"type":"start", "session_id":"xxx"}          ← 会话开始
  ├─ data: {"type":"tool_start", "tool":"query_health_data"} ← 工具调用中
  ├─ data: {"type":"tool", "data":{"tool":"...", "output":"..."}} ← 工具结果
  ├─ data: {"type":"navigation", "data":{...}}           ← 导航指令 ★
  ├─ data: {"type":"content", "data":"根据"}              ← 逐 token 输出
  ├─ data: {"type":"content", "data":"您的"}
  ├─ data: {"type":"content", "data":"数据..."}
  └─ data: {"type":"done", "session_id":"xxx"}           ← 完成
```

### 5.2 后端关键逻辑 (chat.py)

```python
async for event in agent_executor.astream_events(input, version="v1"):
    if kind == "on_tool_start":
        yield SSE("tool_start", tool_name)
    elif kind == "on_tool_end":
        # 关键：检测导航标记
        if tool_name in ("navigate_to_page", "start_patient_enrollment"):
            nav_data = json.loads(tool_output)
            if nav_data.get("__navigation__"):
                yield SSE("navigation", nav_data)   # ★ 发送导航事件
    elif kind == "on_chat_model_stream":
        yield SSE("content", token)
```

### 5.3 前端处理逻辑 (AiChatWidget.vue)

```javascript
// 收到导航事件 → 存储待跳转
case 'navigation':
    ai.navigation = chunk.data         // 显示导航卡片
    pendingNavigation = chunk.data      // 存储待跳转

// 流式完成 → 执行自动跳转
case 'done':
    if (pendingNavigation) {
        setTimeout(() => {
            visible = false                              // 关闭聊天窗
            ElMessage.success(`正在跳转到「${title}」`)    // 提示
            router.push({ path, query: params })         // 跳转 ★
        }, 600)
    }
```

---

## 六、后台系统 Agent (SystemAgentInvoker)

与交互式 Agent 不同，这是**后台单次调用**的 Agent，不走对话流，直接出结论。

### 6.1 触发方式

```
定时任务 (APScheduler)         事件总线 (EventBus)
  │ 每天 8:00                    │ 数据异常
  │ 每小时                       │ 随访逾期
  ▼                              ▼
SystemAgentInvoker.review_patient(user_id, trigger_type)
  │
  ├─ 收集近7天数据: 血糖、血压、药物、预警、随访
  ├─ 构建上下文 prompt
  ├─ 单次 LLM 调用 (temperature=0.3，更确定性)
  └─ 返回结构化结果:
      {
        "summary": "患者近7天血糖波动较大...",
        "risk_level": "high",
        "suggestions": ["建议调整用药方案", ...],
        "needs_human_review": true
      }
```

### 6.2 四种触发类型

| 类型 | 触发时机 | 提示词重点 | 输出 |
|------|----------|-----------|------|
| `daily_summary` | 每天 8:00 | 综合近7天指标，生成健康简报 | 日报通知推送 |
| `overdue_follow_up` | 随访逾期时 | 评估逾期风险，建议紧急程度 | 逾期提醒 |
| `alert_escalation` | 预警未处理 | 分析预警严重度，建议升级策略 | 升级通知 |
| `intervention_review` | 干预方案到期 | 评估干预效果，建议下一步 | 效果评审 |

---

## 七、前端 AI 交互体验

### 7.1 三种交互入口

| 入口 | 组件 | 特点 |
|------|------|------|
| **悬浮球** | AiChatWidget.vue | 全局可用，弹窗式对话，支持自动导航 |
| **全屏对话** | Chat.vue | 多会话管理，工具调用详情可展开 |
| **首次引导** | AiDriveGuide.vue | 2步引导开启 AI 自动驱动功能 |

### 7.2 悬浮球交互流程

```
1. 用户点击右下角悬浮球 → 弹出聊天窗口
2. 输入 "帮我看看张三的血糖趋势"
3. AI 调用 query_health_data → 显示"正在调用工具..."
4. AI 调用 navigate_to_page("health_data", params={tab:"glucose"})
5. 聊天窗显示:
   ┌────────────────────────────────┐
   │ 张三近7天血糖整体偏高，空腹均值  │
   │ 7.8mmol/L，建议关注饮食控制。    │
   │                                │
   │ ┌─────────────────────────┐    │
   │ │ 📍 健康数据        →    │    │  ← 导航卡片
   │ │ 查看详细血糖趋势图表     │    │
   │ └─────────────────────────┘    │
   └────────────────────────────────┘
6. 600ms 后自动关闭弹窗 + 跳转到 /health-data?tab=glucose
7. 用户看到健康数据页面，血糖 tab 已选中
```

### 7.3 导航卡片渲染

```vue
<div class="popup-nav-card" @click="handleNavigate(msg.navigation)">
  <div class="popup-nav-icon">
    <el-icon><Position /></el-icon>    <!-- 导航图标 -->
  </div>
  <div class="popup-nav-info">
    <div class="popup-nav-title">{{ title }}</div>      <!-- "健康数据" -->
    <div class="popup-nav-reason">{{ reason }}</div>     <!-- "查看血糖趋势" -->
  </div>
  <el-icon class="popup-nav-arrow"><ArrowRight /></el-icon>  <!-- 右箭头 -->
</div>
```

---

## 八、技能系统 (Skill Injection)

### 8.1 工作原理

技能是存储在数据库中的**可插拔 system prompt 片段**，根据意图动态注入：

```
数据库 AgentSkill 表:
┌────────────────────────────────────────────────┐
│ code: "uiux_pro_max"                           │
│ name: "UI/UX Pro Max"                          │
│ is_universal: false                            │
│ group_codes: ["profile_followup", "system"]    │
│ system_prompt: "你同时精通 UI/UX 设计..."       │
│ status: 1 (启用)                                │
└────────────────────────────────────────────────┘

当 IntentRouter 匹配到 profile_followup 组时:
  → 该技能的 system_prompt 被追加到系统提示词尾部:

    ## 技能专项指导
    ### UI/UX Pro Max
    你同时精通 UI/UX 设计...
```

### 8.2 管理员后台控制

- 可在"Agent工具管理"页面创建/编辑/禁用技能
- 技能可关联多个工具分组
- `is_universal=true` 的技能始终加载
- 技能可关联具体工具（M:N 关系）

---

## 九、AI 偏好设置 (Auto-Drive)

### 9.1 功能开关

| 功能 | 描述 | 触发方式 |
|------|------|----------|
| `daily_summary` | 每日健康巡检 | 定时 8:00 |
| `measurement_reminder` | 测量提醒 | 定时 7:30 |
| `medication_reminder` | 服药提醒 | 按用药计划 |
| `education_push` | 健康宣教推送 | 7天去重 |
| `follow_up_reminder` | 随访提醒 | 到期前3天 |
| `alert_escalation` | 预警升级通知 | 未处理时 |
| `proactive_chat` | AI 主动对话 | 异常检测时 |

### 9.2 偏好检查链路

```
定时任务/事件 → 检查 AiPreference 表
  ├─ auto_drive_enabled = false → 跳过
  ├─ 具体功能开关 = false → 跳过
  └─ 通过 → 执行 SystemAgentInvoker → 生成通知 → WebSocket 推送
```

---

## 十、关键文件索引

| 文件 | 职责 | 大小 |
|------|------|------|
| `backend/app/agent/agent_core.py` | Agent 主引擎 (意图路由+工具注入+对话) | ~6.5KB |
| `backend/app/agent/system_invoker.py` | 后台 Agent (单次调用) | ~7.2KB |
| `backend/app/agent/prompts.py` | 所有提示词模板 | ~7KB |
| `backend/app/agent/tools.py` | 43个工具实现 | ~125KB |
| `backend/app/api/chat.py` | 流式 SSE 接口 | ~6.5KB |
| `backend/app/api/agent_tool.py` | 工具/技能管理 API | ~8KB |
| `backend/app/services/event_handlers.py` | 7个事件处理器 | ~5KB |
| `backend/app/services/scheduler.py` | 5个定时任务 | ~3KB |
| `frontend/src/components/AiChatWidget.vue` | 悬浮球聊天 UI | ~10KB |
| `frontend/src/views/Chat.vue` | 全屏对话页 | ~5KB |
| `frontend/src/components/AiDriveGuide.vue` | 首次引导 | ~3KB |
| `frontend/src/views/AiSettings.vue` | AI 偏好设置 | ~7KB |

---

## 十一、效果总结

### 已实现能力

| 能力 | 实现方式 | 状态 |
|------|----------|------|
| 自然语言对话 | LangChain Agent + Moonshot LLM | ✅ |
| 流式实时输出 | SSE + astream_events | ✅ |
| 43 个专业工具 | LangChain @tool 装饰器 | ✅ |
| 意图路由 | IntentRouter 按消息选工具组 | ✅ |
| 动态技能注入 | 数据库 AgentSkill → prompt 拼接 | ✅ |
| 页面自动导航 | navigate_to_page → SSE navigation 事件 → auto-jump | ✅ |
| 表单预填 | 导航 params → URL query → 页面读取 | ✅ |
| 建档引导 | start_patient_enrollment + 8步表单 | ✅ |
| 角色自适应 | 医生/营养师/健管师 不同提示词 | ✅ |
| 后台自动巡检 | SystemAgentInvoker + 定时任务 | ✅ |
| AI 偏好控制 | 7 个功能开关 + 首次引导 | ✅ |
| 多会话管理 | AgentMemory + session_id | ✅ |
| WebSocket 实时推送 | 预警/通知/事件 | ✅ |
| 工具后台管理 | 管理员可启停工具/技能 | ✅ |
| 38 个页面导航 | navigate_to_page 路由映射 | ✅ |

### 效果示例

```
用户: "帮我看看张三最近一周的血糖数据"
AI:
  1. 调用 query_health_data → 获取真实数据
  2. 生成文字摘要: "近7天空腹血糖均值7.8，餐后2h均值11.2..."
  3. 调用 navigate_to_page("health_data", params={tab:"glucose"})
  4. 前端自动跳转到健康数据页 → 血糖 tab → 图表可视化

用户: "我要建档"
AI:
  1. 调用 start_patient_enrollment
  2. 生成导航卡片: "慢病建档"
  3. 前端自动跳转到 /patient-profile → 8步建档表单

用户: "记录血糖 6.8"
AI:
  1. 调用 record_health_data(type=glucose, value=6.8)
  2. 返回: "已记录空腹血糖 6.8 mmol/L，控制良好"
  3. 不导航（简单操作直接完成）
```

---

## 十二、可复用的 AI 助手建设方法论

### Step 1: 基座搭建
- 选择 LLM (OpenAI/Moonshot/智谱)
- 接入 LangChain Agent 框架
- 实现 SSE 流式输出
- 搭建基础对话 UI

### Step 2: 工具化
- 将业务 API 封装为 LangChain @tool
- 按领域分组 (减少单次 token 消耗)
- 实现意图路由 (按消息选择工具组)

### Step 3: 提示词工程
- 定义角色 + 能力边界 + 安全红线
- 写明工具使用策略 (何时用工具 vs 何时用知识)
- 加入负面指令 (不要做什么)
- 迭代优化 (观察实际对话 → 修正提示词)

### Step 4: GUI 联动
- 实现导航工具 → SSE navigation 事件 → 自动跳转
- 支持 params 预填表单
- 悬浮球 + 全屏双模式

### Step 5: 后台自动化
- 定时任务触发后台 Agent (低温度、结构化输出)
- 事件驱动：数据异常 → AI 分析 → 通知推送
- 偏好设置：用户控制 AI 自动化程度

### Step 6: 运营管理
- 工具/技能后台可控 (管理员启停)
- 动态技能注入 (不改代码即可增强 AI 能力)
- 会话历史管理 + 性能监控
