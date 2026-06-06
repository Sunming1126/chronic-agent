# 自然语言导航系统对比分析与优化计划

## 一、现有系统 vs 同事方案对比矩阵

### 1. 架构分层对比

| 维度 | 现有系统（已实现） | 同事方案（设计理念） | 差距评估 |
|------|-------------------|---------------------|---------|
| **Tool层** | 51+ @tool 装饰器函数，硬编码在 tools.py（3608行单文件） | 可注册、可版本管理、可热加载 | ⚠️ 单文件膨胀，无版本管理 |
| **Agent层** | ChronicDiseaseAgent + SystemAgentInvoker，两种模式 | 支持多Agent编排、跨场景复用 | ⚠️ Agent固化，不支持编排 |
| **Skill层** | 4个Skill，本质是prompt注入（DB驱动） | 可注册、可扩展、生命周期管控 | ✅ DB驱动已较好，缺质量评分 |
| **意图路由** | 关键词子串匹配（intent_router.py，49行） | 支持NLU级别的意图理解 | ⚠️ 过于简单，易误判 |
| **导航机制** | navigate_to_page + SSE navigation事件 + 自动跳转 | 标准化路由格式 + 事件封装 + 权限校验 | ✅ 核心链路完整，缺标准化 |
| **前端路由** | DB菜单驱动动态路由（SysMenu → vue-router） | 标准化格式：列表/编辑/新增 | ⚠️ 路由无统一命名规范 |
| **权限控制** | 全局JWT中间件 + 角色菜单关联 | 路由级权限校验 + 工具级权限 | ⚠️ 缺工具级权限控制 |
| **可视化管理** | 无管理界面 | Tool/Agent/Skill可视化编排 | ❌ 完全缺失 |
| **调用统计** | 无 | 调用统计、失效清理、质量评分 | ❌ 完全缺失 |
| **审计日志** | 无（仅ChatHistory） | 全链路审计 | ❌ 完全缺失 |

### 2. 能力五维评估

```
                可复用    可扩展    可注册    可视化    可治理
现有系统         ★★★☆    ★★★☆    ★★★★    ★☆☆☆    ★★☆☆
同事方案(目标)   ★★★★★   ★★★★★   ★★★★★   ★★★★★   ★★★★★
```

---

## 二、现有系统的优势（保留/精华）

### ✅ 1. 导航作为一等公民
- `navigate_to_page` 是 universal tool，任何意图下都可触发
- SSE 有专属 `navigation` 事件类型，前端有 NavigationCard 组件
- 参数预填（params → query params → form prefill）链路完整
- **评价：这是核心竞争力，同事方案中未见如此完整的实现**

### ✅ 2. 数据库驱动的菜单/工具/技能
- SysMenu → 动态路由（无需改代码增加页面）
- AgentTool / AgentToolGroup → 工具启停
- AgentSkill → 技能注入
- **评价：可注册维度已达到较好水平**

### ✅ 3. 导航建议系统（PAGE_SUGGESTIONS）
- 根据目标页面推荐下一步操作
- 后端注入 suggestions 到导航响应
- **评价：引导式交互，优于大多数方案**

### ✅ 4. 建档流程的信息预填
- 对话中收集的信息 → `start_patient_enrollment` → URL params → 表单预填
- **评价：Agent与表单的深度集成，实用价值高**

### ✅ 5. 双模Agent（交互 + 后台）
- ChronicDiseaseAgent：交互式，工具调用，流式
- SystemAgentInvoker：定时任务，单次调用，模板化
- **评价：职责分离清晰**

---

## 三、现有系统的不足（需优化/糟粕）

### ❌ 1. tools.py 单文件膨胀（3608行）
- **问题**：所有51个工具函数 + PAGE_ROUTES_MAP + PAGE_SUGGESTIONS 都在一个文件
- **影响**：维护困难、加载慢、无法按需注册
- **同事方案优势**：组件化注册、热加载

### ❌ 2. 意图路由过于简单
- **问题**：纯关键词子串匹配，`if kw in message`
- **影响**：
  - "我不想看血糖"也会匹配到 health_data 组
  - 多意图无法处理（"查血糖然后建档"）
  - 无意图置信度，无兜底策略
- **同事方案优势**：支持更精确的意图理解

### ❌ 3. 路由命名无标准化
- **问题**：PAGE_ROUTES_MAP 中 key 命名随意
  - `patient_mgmt` vs `patient_profile` vs `patient_tag`（不统一）
  - 无 `/edit/{id}` `/add` 等标准CRUD路由
- **同事方案优势**：列表页 `xxx`、编辑页 `xxx/edit/{id}`、新增页 `xxx/add/{id}`

### ❌ 4. 无工具调用统计与治理
- **问题**：不知道哪些工具被频繁使用、哪些从未使用、调用成功率如何
- **影响**：无法优化工具集、无法发现问题工具
- **同事方案优势**：调用统计、失效清理、质量评分

### ❌ 5. 无可视化管理界面
- **问题**：工具/技能/路由的管理全靠改代码 + seed脚本
- **影响**：非开发人员无法管理
- **同事方案优势**：可视化编排界面

### ❌ 6. 缺少工具级权限控制
- **问题**：所有工具对所有角色可用，无细粒度权限
- **影响**：护士可能调用管理员工具
- **同事方案优势**：权限 + 审计全生命周期

### ❌ 7. 前端导航事件缺乏封装
- **问题**：导航处理分散在 `useAiChat.ts`、`AiChatPanel.vue`、`AiChatWidget.vue`
- **影响**：新增导航行为需改多处代码
- **同事方案优势**：统一事件封装

---

## 四、优化改造计划

### Phase 1：核心架构重构（优先级最高）

#### 1.1 Tool 模块化拆分
**目标**：将 tools.py 3608行拆分为模块化结构

```
backend/app/agent/tools/
├── __init__.py          # 统一导出 get_agent_tools()
├── registry.py          # 工具注册器（装饰器 + 自动发现）
├── base.py              # 基础工具类/装饰器
├── health_data.py       # 健康数据工具（5个）
├── medication.py        # 用药工具（3个）
├── lifestyle.py         # 生活方式工具（4个）
├── profile.py           # 档案管理工具（6个）
├── alert.py             # 预警干预工具（10个）
├── navigation.py        # 导航工具 + PAGE_ROUTES_MAP + PAGE_SUGGESTIONS
├── knowledge.py         # 知识库工具（2个）
├── system.py            # 系统管理工具（2个）
├── questionnaire.py     # 问卷工具（3个）
├── tag.py               # 标签工具（2个）
├── message.py           # 消息工具（2个）
├── satisfaction.py      # 满意度工具（1个）
├── performance.py       # 绩效工具（1个）
└── followup.py          # 随访工具（7个）
```

**核心设计 — 工具注册器**：
```python
# registry.py
class ToolRegistry:
    _tools: dict[str, ToolMeta] = {}

    @classmethod
    def register(cls, name: str, group: str, description: str):
        """装饰器：自动注册工具到全局注册表"""
        def decorator(func):
            cls._tools[name] = ToolMeta(
                name=name, group=group, description=description,
                func=func, version="1.0"
            )
            return tool(func)  # 包裹 LangChain @tool
        return decorator

    @classmethod
    def get_all(cls) -> list:
        return [t.func for t in cls._tools.values()]

    @classmethod
    def get_by_groups(cls, groups: list[str]) -> list:
        return [t.func for t in cls._tools.values() if t.group in groups]
```

#### 1.2 意图路由增强
**目标**：从纯关键词匹配升级为多策略意图识别

```python
# intent_router.py 重构
class IntentRouter:
    def route(self, message: str) -> IntentResult:
        """多策略意图识别"""
        # 策略1: 否定词过滤（"不想看血糖" → 不匹配 health_data）
        negation_words = ["不想", "不要", "别", "不用", "取消"]
        cleaned = self._filter_negation(message, negation_words)

        # 策略2: 关键词匹配（保留现有逻辑作为基线）
        keyword_matches = self._keyword_match(cleaned)

        # 策略3: 多意图拆分（"查血糖然后建档" → [health_data, profile_followup]）
        multi_intents = self._split_compound_intent(cleaned)

        # 策略4: 置信度评分
        scored = self._score_intents(keyword_matches + multi_intents)

        # 策略5: 兜底策略（无匹配时走全工具集）
        if not scored:
            return IntentResult(groups=["universal"], confidence=0.3, fallback=True)

        return IntentResult(
            groups=[s.group for s in scored if s.score > 0.5],
            confidence=max(s.score for s in scored),
            fallback=False
        )
```

#### 1.3 路由命名标准化
**目标**：统一前端路由命名规范

```python
# 标准化路由格式
PAGE_ROUTES_MAP = {
    # 模块.操作 格式
    "patient.list":     {"path": "/patient",              "title": "患者列表"},
    "patient.detail":   {"path": "/patient/:id",          "title": "患者详情"},
    "patient.add":      {"path": "/patient/add",          "title": "新增患者"},
    "patient.edit":     {"path": "/patient/edit/:id",     "title": "编辑患者"},
    "patient.profile":  {"path": "/patient-profile",      "title": "慢病建档"},

    "health.data":      {"path": "/health-data",          "title": "健康数据"},
    "health.report":    {"path": "/health-report",        "title": "健康报告"},
    "health.goal":      {"path": "/health-goal",          "title": "健康目标"},

    "followup.list":    {"path": "/followup",             "title": "随访列表"},
    "followup.edit":    {"path": "/followup/edit/:id",    "title": "编辑随访"},

    "alert.list":       {"path": "/alerts",               "title": "预警中心"},

    "questionnaire.list": {"path": "/questionnaire",      "title": "问卷管理"},
    "questionnaire.edit": {"path": "/questionnaire/edit/:id", "title": "编辑问卷"},
    "questionnaire.add":  {"path": "/questionnaire/add",  "title": "新建问卷"},
    # ... 其余模块同理
}

# 旧 key 兼容映射（平滑过渡）
ROUTE_ALIASES = {
    "patient_mgmt": "patient.list",
    "patient_profile": "patient.profile",
    "health_data": "health.data",
    "alerts": "alert.list",
    # ...
}
```

---

### Phase 2：治理能力建设

#### 2.1 工具调用统计
**目标**：记录每次工具调用，支持分析和治理

```python
# 新增模型: models/agent_audit.py
class AgentToolCall(Base):
    __tablename__ = "agent_tool_calls"
    id = Column(Integer, primary_key=True)
    tool_name = Column(String(100), index=True)
    tool_group = Column(String(50))
    user_id = Column(Integer, ForeignKey("users.id"))
    session_id = Column(String(50))
    input_params = Column(JSON)           # 输入参数（脱敏）
    output_summary = Column(String(500))  # 输出摘要
    success = Column(Boolean, default=True)
    error_message = Column(String(500), nullable=True)
    duration_ms = Column(Integer)         # 执行耗时
    created_at = Column(DateTime, default=func.now())

class AgentToolStats(Base):
    """工具统计快照（每日聚合）"""
    __tablename__ = "agent_tool_stats"
    id = Column(Integer, primary_key=True)
    tool_name = Column(String(100), index=True)
    date = Column(Date, index=True)
    call_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    avg_duration_ms = Column(Integer)
    unique_users = Column(Integer)
```

**统计中间件**：
```python
# registry.py 增强
@classmethod
def register(cls, name, group, description):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = await func(*args, **kwargs)
                cls._log_call(name, group, kwargs, result, True, None, start)
                return result
            except Exception as e:
                cls._log_call(name, group, kwargs, None, False, str(e), start)
                raise
        # ... register logic
    return decorator
```

#### 2.2 工具级权限控制
**目标**：不同角色可使用不同工具

```python
# 增强 AgentTool 模型
class AgentTool(Base):
    # ... 现有字段
    allowed_roles = Column(JSON, default=list)  # ["doctor", "nurse", "admin"]
    requires_permission = Column(String(100), nullable=True)  # 特殊权限码

# 工具过滤增强
def get_tools_by_groups(all_tools, groups, db, user_role=None):
    """按组 + 角色过滤工具"""
    filtered = []
    for t in all_tools:
        meta = ToolRegistry.get_meta(t.name)
        if meta.group not in groups and meta.group != "universal":
            continue
        # 角色权限检查
        db_tool = db.query(AgentTool).filter_by(name=meta.name).first()
        if db_tool and db_tool.allowed_roles:
            if user_role not in db_tool.allowed_roles:
                continue
        filtered.append(t)
    return filtered
```

#### 2.3 审计日志
**目标**：全链路审计（意图识别 → 工具选择 → 执行结果 → 导航）

```python
class AgentAuditLog(Base):
    __tablename__ = "agent_audit_logs"
    id = Column(Integer, primary_key=True)
    session_id = Column(String(50), index=True)
    user_id = Column(Integer)
    stage = Column(String(30))    # intent_route | tool_select | tool_exec | navigate | response
    detail = Column(JSON)          # 阶段详情
    created_at = Column(DateTime, default=func.now())
```

---

### Phase 3：前端导航增强

#### 3.1 统一导航事件总线
**目标**：封装导航处理，消除分散代码

```typescript
// frontend/src/composables/useNavigation.ts
export function useNavigation() {
  const router = useRouter()

  /**
   * 处理Agent导航指令（统一入口）
   */
  function handleAgentNavigation(nav: NavigationAction) {
    // 1. 权限校验
    if (!hasRoutePermission(nav.path)) {
      ElMessage.warning('您没有访问该页面的权限')
      return
    }
    // 2. 参数标准化
    const query = normalizeParams(nav.params)
    // 3. 路由跳转
    router.push({ path: nav.path, query })
    // 4. 通知
    ElMessage.success(`正在跳转到「${nav.title}」`)
  }

  /**
   * 权限检查
   */
  function hasRoutePermission(path: string): boolean {
    const menuStore = useMenuStore()
    return menuStore.allRoutes.some(r => r.path === path)
  }

  /**
   * 参数标准化（处理嵌套对象 → 扁平query）
   */
  function normalizeParams(params?: Record<string, any>) {
    if (!params) return {}
    const query: Record<string, string> = {}
    for (const [k, v] of Object.entries(params)) {
      query[k] = typeof v === 'object' ? JSON.stringify(v) : String(v)
    }
    return query
  }

  return { handleAgentNavigation, hasRoutePermission }
}
```

#### 3.2 导航卡片组件化
**目标**：统一 NavigationCard 为独立组件

```vue
<!-- frontend/src/components/NavigationCard.vue -->
<template>
  <div class="nav-card" @click="handleNavigate">
    <div class="nav-card__icon">
      <el-icon><Position /></el-icon>
    </div>
    <div class="nav-card__content">
      <div class="nav-card__title">{{ navigation.title }}</div>
      <div class="nav-card__reason">{{ navigation.reason }}</div>
    </div>
    <div class="nav-card__arrow">→</div>
  </div>
  <div v-if="navigation.suggestions?.length" class="nav-suggestions">
    <span
      v-for="sug in navigation.suggestions"
      :key="sug.path"
      class="nav-suggestion-chip"
      @click.stop="handleSuggestion(sug)"
    >
      {{ sug.label }}
    </span>
  </div>
</template>

<script setup lang="ts">
import { useNavigation } from '@/composables/useNavigation'
const { handleAgentNavigation } = useNavigation()

const props = defineProps<{
  navigation: NavigationAction
}>()

function handleNavigate() {
  handleAgentNavigation(props.navigation)
}

function handleSuggestion(sug: NavigationSuggestion) {
  handleAgentNavigation({
    path: sug.path,
    title: sug.title || sug.label,
    reason: '',
    params: {}
  })
}
</script>
```

---

### Phase 4：可视化管理（远期）

#### 4.1 Agent管理后台页面
**目标**：非开发人员可管理工具/技能/路由

**页面规划**：
| 页面 | 功能 |
|------|------|
| `/admin/agent-tools` | 工具列表、启停、权限配置、调用统计图表 |
| `/admin/agent-skills` | 技能管理、prompt编辑、关联工具组 |
| `/admin/agent-routes` | 导航路由映射管理、别名配置 |
| `/admin/agent-audit` | 审计日志查询、调用链路追踪 |
| `/admin/agent-stats` | 工具调用排行、成功率、耗时分布 |

#### 4.2 调用链路可视化
**目标**：可追踪一次对话的完整处理链路

```
用户消息 → 意图识别结果 → 加载的工具组 → 注入的技能 → 工具调用序列 → 导航指令 → 最终响应
```

---

## 五、实施优先级排序

| 序号 | 改造项 | 优先级 | 复杂度 | 价值 | 预估文件变更 |
|------|--------|--------|--------|------|-------------|
| 1 | Tool模块化拆分 | P0 | 中 | 高 | 新增15文件，删1文件 |
| 2 | 意图路由增强 | P0 | 中 | 高 | 改1文件 |
| 3 | 路由命名标准化 | P1 | 低 | 中 | 改2文件（向后兼容） |
| 4 | 前端导航事件封装 | P1 | 低 | 中 | 新增2文件，改3文件 |
| 5 | 工具调用统计 | P1 | 中 | 高 | 新增2文件，改1文件 |
| 6 | 工具级权限控制 | P2 | 中 | 中 | 改3文件 |
| 7 | 审计日志 | P2 | 低 | 中 | 新增1文件，改1文件 |
| 8 | Agent管理后台 | P3 | 高 | 高 | 新增5+页面 |
| 9 | 调用链路可视化 | P3 | 高 | 中 | 新增2+页面 |

---

## 六、总结

### 取其精华（从同事方案吸收）
1. **标准化路由格式** — `模块.操作` 命名 + 列表/编辑/新增标准路径
2. **工具注册器模式** — 装饰器自动注册，替代手动维护列表
3. **调用统计与治理** — 从"能用"升级为"可管"
4. **工具级权限** — 角色感知的工具过滤
5. **可视化管理** — 让非开发人员也能配置

### 去其糟粕（现有系统保留优势）
1. **保留** navigate_to_page 一等公民地位和SSE navigation事件
2. **保留** DB驱动的菜单/工具/技能注册机制
3. **保留** PAGE_SUGGESTIONS 智能建议系统
4. **保留** 建档信息预填的完整链路
5. **不采纳** 过度抽象的编排引擎（当前系统规模不需要）
6. **不采纳** 热代码生成（安全风险高，当前阶段不适合）

### 核心原则
> 在保持现有系统"导航即服务"核心优势的基础上，重点补齐 **可治理**（调用统计/审计/权限）和 **可维护**（工具模块化/路由标准化）两个短板，远期再考虑可视化管理界面。
