# 慢病管理AI智能体系统扩展设计文档

> 日期: 2026-02-27
> 定位: 可演进的MVP，架构预留扩展点
> 策略: 方案B - 全链路薄切片，3阶段交付

---

## 一、系统定位

智能分析慢病患者（高血压、糖尿病、冠心病、COPD等）的健康状况、诊疗和生活习惯数据，生成个性化管理方案（用药调整、饮食运动干预等）。通过大模型赋能"三师共管"（医生+营养师+健康管理师）实现主动干预式管理。

### 已有能力
- AI对话Agent（16个工具，SSE流式响应）
- 健康数据监测（血糖/血压/体重手动录入）
- 用药管理+依从性追踪
- 饮食记录+营养分析
- 运动记录+卡路里估算
- 健康报告（周/月）
- 健康目标+进度追踪
- 5维度风险评估+仪表盘
- 提醒系统（Reminder模型）

### 需求差距
| 需求模块 | 现有能力 | 缺失部分 |
|---------|---------|---------|
| 慢病建档 | User模型仅disease_type枚举 | 多病种、家族史、危险因素、基线数据 |
| 健康监测-设备 | 手动录入 | 设备对接接口、自动上传、设备绑定 |
| 智能预警 | Agent提示词有阈值但无自动触发 | 预警引擎、通知系统、预警记录 |
| 随访管理 | 简单Reminder | 随访计划模板、结构化记录、到期提醒 |
| 三师共管 | 无角色系统 | 角色视角、干预方案、任务分配、健康教育 |
| 效果评估 | 个体风险评分 | 控制率、并发症追踪、群体统计、KPI |

---

## 二、新增模块设计

### 2.1 慢病建档

#### 模型: PatientProfile (patient_profiles表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | 一对一关联 |
| diseases | JSON | ["hypertension","diabetes","chd","copd"] |
| family_history | JSON | {"hypertension":true,"diabetes":true,"chd":false} |
| risk_factors | JSON | {"smoking":true,"drinking":false,"sedentary":true} |
| allergy_history | String(500) | 药物过敏史 |
| medical_history | Text | 既往病史 |
| diagnosis_date | Date | 首次确诊日期 |
| managing_doctor | String(100) | 管理医生（P3扩展为FK） |
| risk_level | String(20) | low/medium/high/critical |
| baseline_data | JSON | 建档时基线指标快照 |

#### API
- `POST /api/patient/profile` — 创建/更新建档
- `GET /api/patient/profile/{user_id}` — 获取建档信息
- `GET /api/patient/risk-factors/{user_id}` — 危险因素评估

#### Agent工具
- `get_patient_profile` — 获取患者完整档案
- `assess_risk_factors` — 评估危险因素并给建议

#### 前端
- 新增「慢病建档」侧边栏入口
- 建档表单页：基本信息 + 病种多选 + 家族史勾选 + 危险因素问卷 + 基线数据录入

---

### 2.2 智能预警系统

#### 模型: Alert (alerts表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| alert_type | String(30) | blood_glucose_high/low, blood_pressure_high, heart_rate, follow_up_due, custom |
| severity | String(20) | warning/critical/emergency |
| title | String(200) | |
| message | Text | 详细描述+建议 |
| trigger_value | String(100) | 触发值 |
| threshold | String(100) | 阈值 |
| source_data_id | Integer | 关联健康数据ID |
| is_read | Boolean | |
| is_handled | Boolean | |
| handled_by | String(100) | 处理人 |
| handled_note | Text | |

#### 模型: AlertRule (alert_rules表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | NULL=全局规则 |
| metric_type | String(30) | blood_glucose/blood_pressure/heart_rate/weight |
| condition | String(20) | gt/lt/gte/lte |
| threshold_value | Float | |
| severity | String(20) | warning/critical/emergency |
| is_active | Boolean | |

#### 默认预警规则
- 血糖 > 16.7 → emergency
- 血糖 < 3.0 → emergency
- 血糖 > 10.0 → warning
- 收缩压 > 180 → emergency
- 收缩压 > 140 → warning

#### 预警引擎
健康数据录入API写入后自动匹配AlertRule，命中则创建Alert + WebSocket推送。

#### WebSocket通知
- 后端: `WebSocket /ws/alerts/{user_id}`
- 前端: 全局监听，ElNotification弹窗 + Header铃铛角标

#### API
- `GET /api/alert/{user_id}` — 预警列表
- `PUT /api/alert/{alert_id}/read` — 标记已读
- `PUT /api/alert/{alert_id}/handle` — 处理预警
- `GET /api/alert/rules/{user_id}` — 获取预警规则
- `POST /api/alert/rules` — 自定义预警规则

#### Agent工具
- `check_alerts` — 查询最近预警
- `manage_alert_rules` — 管理预警阈值

#### 前端
- Header铃铛 + 未读角标
- 「预警中心」页面
- 预警规则设置

---

### 2.3 设备对接（模拟）

#### 模型: Device (devices表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| device_type | String(30) | glucometer/bp_monitor/weight_scale/fitness_band |
| device_name | String(100) | |
| device_sn | String(100) | 设备序列号（唯一） |
| brand | String(50) | |
| status | String(20) | bound/unbound/offline |
| last_sync_at | DateTime | |
| bind_at | DateTime | |

#### API
- `POST /api/device/bind` — 绑定设备
- `GET /api/device/{user_id}` — 设备列表
- `DELETE /api/device/{device_id}` — 解绑
- `POST /api/device/data` — 设备数据上传（核心接口）

数据上传接口逻辑:
1. 通过device_sn查找设备→确认绑定用户
2. 按data_type写入对应健康数据表
3. 触发预警检查钩子
4. 更新设备last_sync_at

#### 模拟脚本
`scripts/simulate_device.py` — 模拟各类设备定时上报数据

#### Agent工具
- `query_devices` — 查询已绑定设备和同步状态

#### 前端
- 「设备管理」页面：设备卡片 + 绑定对话框 + 模拟上传按钮

---

### 2.4 随访管理

#### 模型: FollowUpPlan (follow_up_plans表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| plan_name | String(200) | |
| disease_type | String(50) | hypertension/diabetes/chd/copd |
| frequency | String(30) | monthly/quarterly/semi_annual |
| risk_level | String(20) | |
| next_follow_date | Date | |
| total_visits | Integer | 0=持续 |
| completed_visits | Integer | |
| status | String(20) | active/paused/completed |
| template | JSON | 随访检查项目模板 |

#### 模型: FollowUpRecord (follow_up_records表)
| 字段 | 类型 | 说明 |
|------|------|------|
| plan_id | FK(follow_up_plans) | |
| user_id | FK(users) | |
| visit_date | DateTime | |
| visit_type | String(20) | scheduled/unscheduled |
| visitor | String(100) | 随访人 |
| vital_signs | JSON | {"bp":"130/85","glucose":6.5,...} |
| symptoms | JSON | ["头晕","乏力"] |
| lifestyle | JSON | {"smoking":false,...} |
| medication_review | JSON | {"adherence":"good",...} |
| exam_results | JSON | {"HbA1c":6.8,...} |
| assessment | String(20) | improved/stable/worsened/critical |
| ai_suggestion | Text | |
| next_follow_date | Date | |
| notes | Text | |

#### 内置随访模板（按国家基本公卫规范）
- 高血压：每季度，检查血压/BMI/生活方式/用药/并发症
- 糖尿病：每季度，检查血糖/HbA1c/足部/眼底/用药
- 冠心病：每月(高危)/每季度(稳定)
- COPD：每季度，检查肺功能/症状/用药

#### 到期提醒
扫描next_follow_date <= 今天+3天的记录，生成Alert + WebSocket推送

#### API
- `POST /api/follow-up/plan` — 创建随访计划
- `GET /api/follow-up/plan/{user_id}` — 计划列表
- `POST /api/follow-up/record` — 录入随访记录
- `GET /api/follow-up/record/{user_id}` — 记录列表
- `GET /api/follow-up/templates` — 随访模板

#### Agent工具
- `manage_follow_up` — 创建/查询随访计划
- `record_follow_up` — 录入随访记录+AI建议

#### 前端
- 「随访管理」侧边栏入口
- 计划列表 + 创建对话框
- 结构化随访记录表单
- 随访时间线展示

---

### 2.5 三师共管（模拟角色视角）

#### 角色定义（前端切换，不做认证）
| 角色 | 关注点 | 可见模块 |
|------|--------|---------|
| doctor | 诊疗决策 | 全部数据+用药调整+随访评估+预警处理 |
| nutritionist | 饮食干预 | 饮食记录+营养分析+饮食目标+饮食教育 |
| health_manager | 日常管理 | 运动记录+目标跟踪+随访安排+健康教育+设备管理 |

#### 模型: InterventionPlan (intervention_plans表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | 患者 |
| role | String(30) | doctor/nutritionist/health_manager |
| creator_name | String(100) | |
| plan_type | String(30) | medication/diet/exercise/comprehensive |
| title | String(200) | |
| content | JSON | 方案详情 |
| ai_generated | Boolean | |
| status | String(20) | draft/active/completed/cancelled |
| start_date | Date | |
| end_date | Date | |

#### 模型: HealthEducation (health_educations表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| title | String(200) | |
| content | Text | |
| category | String(30) | medication/diet/exercise/disease/lifestyle |
| pushed_by | String(30) | doctor/nutritionist/health_manager/system |
| is_read | Boolean | |

#### API
- `POST /api/intervention/plan` — 创建干预方案（支持ai_generate=true）
- `GET /api/intervention/plan/{user_id}` — 方案列表
- `PUT /api/intervention/plan/{plan_id}` — 更新方案
- `POST /api/education/push` — 推送健康教育
- `GET /api/education/{user_id}` — 教育列表
- `PUT /api/education/{education_id}/read` — 标记已读

#### Agent工具
- `generate_intervention_plan` — AI生成干预方案
- `push_health_education` — 推送健康教育

#### 前端
- Header角色切换器（下拉选择视角）
- 侧边栏按角色过滤菜单
- 「干预方案」页面 + AI生成按钮
- 「健康教育」页面
- AI对话根据角色调整系统提示词

---

### 2.6 效果评估

#### 模型: ControlRateRecord (control_rate_records表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| period_type | String(20) | monthly/quarterly/annual |
| period_start | Date | |
| period_end | Date | |
| glucose_control | JSON | {total_readings, in_target, rate, target} |
| bp_control | JSON | {total_readings, in_target, rate, target} |
| hba1c_estimate | Float | |
| weight_change | Float | |
| medication_adherence | Float | |
| exercise_compliance | Float | |
| overall_score | Float | 0-100 |
| trend | String(20) | improving/stable/worsening |

#### 模型: Complication (complications表)
| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users) | |
| complication_type | String(50) | diabetic_retinopathy/nephropathy/coronary/stroke/... |
| name | String(200) | |
| diagnosed_date | Date | |
| severity | String(20) | mild/moderate/severe |
| status | String(20) | active/managed/resolved |
| notes | Text | |

#### KPI指标
| KPI | 计算方式 | 达标标准 |
|-----|---------|---------|
| 血糖控制率 | 空腹<7.0的比例 | ≥50% |
| 血压控制率 | <140/90的比例 | ≥60% |
| 用药依从率 | taken/(taken+missed) | ≥80% |
| 随访完成率 | completed/scheduled | ≥90% |
| 运动达标率 | ≥150min/周的比例 | ≥60% |
| 并发症发生率 | 新发/总管理人数 | <5% |

#### API
- `POST /api/evaluation/control-rate/{user_id}` — 生成控制率记录
- `GET /api/evaluation/control-rate/{user_id}` — 控制率历史
- `POST /api/evaluation/complication` — 记录并发症
- `GET /api/evaluation/complication/{user_id}` — 并发症列表
- `GET /api/evaluation/population` — 群体统计
- `GET /api/evaluation/kpi` — KPI看板

#### Agent工具
- `evaluate_control_rate` — 计算控制率
- `track_complications` — 查询/记录并发症

#### 前端
- 「效果评估」侧边栏入口
- 个体评估Tab：控制率折线图 + 达标状态卡 + 并发症列表
- 群体统计Tab：病种控制率柱状图 + KPI仪表盘 + 患者排名表

---

## 三、分阶段交付

### P1: 全模块骨架（核心CRUD + 基本展示）
| 模块 | P1范围 |
|------|--------|
| 慢病建档 | PatientProfile模型 + 创建/查询API + 建档表单页 |
| 智能预警 | Alert+AlertRule模型 + 默认规则 + 录数据时自动检查 + 预警列表页 + Header铃铛 |
| 设备对接 | Device模型 + 绑定/列表API + 数据上传接口 + 设备管理页 + 模拟脚本 |
| 随访管理 | FollowUpPlan+FollowUpRecord模型 + CRUD API + 4个病种模板 + 计划列表页+记录表单 |
| 三师共管 | InterventionPlan+HealthEducation模型 + CRUD API + 前端角色切换器+菜单过滤 |
| 效果评估 | ControlRateRecord+Complication模型 + 控制率生成/查询API + 个体评估页 |

交付物: 8个新模型、~30个新API、6个新前端页面、前端角色切换

### P2: 智能化增强（AI + 实时 + 联动）
| 模块 | P2范围 |
|------|--------|
| 智能预警 | WebSocket实时推送 + 预警处理流程 + 规则自定义页 |
| 随访管理 | 到期自动提醒 + AI随访建议 + 时间线展示 |
| 三师共管 | AI一键生成干预方案 + 健康教育推送 + AI对话角色适配 |
| 效果评估 | 群体统计API + KPI看板 + 并发症风险预测 |

交付物: WebSocket通知、6个新Agent工具、AI方案生成、群体统计

### P3: 体验打磨 + 数据闭环
| 模块 | P3范围 |
|------|--------|
| 全局 | 模拟10个不同病种患者数据 |
| 设备对接 | 模拟脚本定时上传 + 设备状态面板 |
| 效果评估 | 患者排名表 + 控制率趋势图 + 导出 |
| AI增强 | 知识库JSON对接Agent + 提示词全面升级 |
| 前端体验 | 角色化仪表盘 + 通知中心 + UI打磨 |
