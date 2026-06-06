<template>
  <div class="workstation-container">
    <!-- 左侧患者列表 -->
    <div class="patient-sidebar">
      <div class="sidebar-header">
        <h3>患者列表</h3>
      </div>
      <div class="sidebar-filters">
        <el-input v-model="searchKeyword" placeholder="搜索姓名/手机/身份证" clearable
          :prefix-icon="Search" @input="debouncedSearch" />
        <el-select v-model="filterDisease" placeholder="病种筛选" clearable @change="loadPatients" style="margin-top:8px">
          <el-option label="全部" value="" />
          <el-option label="糖尿病" value="diabetes" />
          <el-option label="高血压" value="hypertension" />
          <el-option label="合并" value="both" />
        </el-select>
        <el-select v-model="filterRisk" placeholder="风险等级" clearable @change="loadPatients" style="margin-top:8px">
          <el-option label="全部" value="" />
          <el-option label="高风险" value="high" />
          <el-option label="中风险" value="medium" />
          <el-option label="低风险" value="low" />
        </el-select>
      </div>
      <div class="patient-list" v-loading="listLoading">
        <div v-for="p in patients" :key="p.id"
          class="patient-item" :class="{ active: selectedId === p.id }"
          @click="selectPatient(p)">
          <div class="patient-item-top">
            <span class="patient-name">{{ p.name }}</span>
            <el-tag v-if="p.risk_level === 'high'" type="danger" size="small" round>高风险</el-tag>
            <el-tag v-else-if="p.risk_level === 'medium'" type="warning" size="small" round>中风险</el-tag>
            <el-tag v-else size="small" round>低风险</el-tag>
          </div>
          <div class="patient-item-meta">
            <span>{{ p.gender === 'male' ? '男' : '女' }} {{ p.age }}岁</span>
            <el-tag v-for="d in (p.diseases || []).slice(0, 2)" :key="d" size="small"
              style="margin-left:4px" :type="d === 'diabetes' ? 'warning' : 'primary'">
              {{ diseaseLabel(d) }}
            </el-tag>
          </div>
        </div>
        <el-empty v-if="!listLoading && patients.length === 0" description="暂无患者" :image-size="60" />
      </div>
      <div class="sidebar-pagination">
        <el-button text :disabled="page <= 1" @click="page--; loadPatients()">上一页</el-button>
        <span class="page-info">{{ page }}/{{ totalPages }} ({{ total }}人)</span>
        <el-button text :disabled="page >= totalPages" @click="page++; loadPatients()">下一页</el-button>
      </div>
    </div>

    <!-- 右侧工作面板 -->
    <div class="work-panel" v-if="selectedPatient">
      <!-- 顶部患者概览条 -->
      <div class="patient-banner">
        <div class="banner-info">
          <span class="banner-name">{{ selectedPatient.name }}</span>
          <span class="banner-meta">
            {{ selectedPatient.gender === 'male' ? '男' : '女' }}
            {{ selectedPatient.age }}岁
          </span>
          <el-tag v-for="d in (selectedPatient.diseases || [])" :key="d" size="small"
            :type="d === 'diabetes' ? 'warning' : 'primary'" style="margin-left:6px">
            {{ diseaseLabel(d) }}
          </el-tag>
          <el-tag v-if="selectedPatient.risk_level === 'high'" type="danger" size="small" style="margin-left:6px">高风险</el-tag>
          <el-tag v-else-if="selectedPatient.risk_level === 'medium'" type="warning" size="small" style="margin-left:6px">中风险</el-tag>
          <el-tag v-else size="small" type="success" style="margin-left:6px">低风险</el-tag>
        </div>
        <div class="banner-actions">
          <el-tag v-if="wsData?.alerts?.unread_count" type="danger" effect="dark" round>
            {{ wsData.alerts.unread_count }} 条未处理预警
          </el-tag>
        </div>
      </div>

      <!-- Tab 区域 -->
      <el-tabs v-model="activeTab" class="work-tabs">
        <el-tab-pane label="档案" name="profile" />
        <el-tab-pane label="监测" name="monitor" />
        <el-tab-pane label="预警" name="alert" />
        <el-tab-pane label="评估" name="evaluation" />
      </el-tabs>

      <!-- 主内容区 -->
      <div class="tab-content" v-loading="dataLoading">
        <!-- ═══════ Tab 1: 档案 ═══════ -->
        <template v-if="activeTab === 'profile' && wsData">
          <div class="stat-cards">
            <div class="stat-card blue">
              <div class="stat-card-top">建档进度</div>
              <div class="stat-card-value">{{ wsData.profile_summary.completed_steps }}/{{ wsData.profile_summary.total_steps }}</div>
              <el-progress :percentage="wsData.profile_summary.completed_steps / wsData.profile_summary.total_steps * 100"
                :show-text="false" :stroke-width="4" color="#F97316" />
            </div>
            <div class="stat-card orange">
              <div class="stat-card-top">确诊病种</div>
              <div class="stat-card-tags">
                <el-tag v-for="d in (wsData.profile_summary.diseases || [])" :key="d" size="small" type="warning">
                  {{ diseaseLabel(d) }}
                </el-tag>
                <span v-if="!(wsData.profile_summary.diseases || []).length" class="no-data">暂无</span>
              </div>
            </div>
            <div class="stat-card purple">
              <div class="stat-card-top">管理等级</div>
              <div class="stat-card-value">{{ levelLabel(wsData.profile_summary.management_level) }}</div>
            </div>
            <div class="stat-card green">
              <div class="stat-card-top">管理时长</div>
              <div class="stat-card-value">{{ wsData.profile_summary.enrollment_days }} 天</div>
            </div>
          </div>

          <div class="profile-sections">
            <!-- 基本信息 -->
            <el-card shadow="hover" class="section-card">
              <template #header><span class="section-title">基本信息</span></template>
              <el-descriptions :column="2" border size="small">
                <el-descriptions-item label="身份证号">{{ wsData.profile_summary.basic_info.id_card_no || '-' }}</el-descriptions-item>
                <el-descriptions-item label="民族">{{ wsData.profile_summary.basic_info.ethnicity || '-' }}</el-descriptions-item>
                <el-descriptions-item label="职业">{{ wsData.profile_summary.basic_info.occupation || '-' }}</el-descriptions-item>
                <el-descriptions-item label="婚姻状况">{{ wsData.profile_summary.basic_info.marital_status || '-' }}</el-descriptions-item>
                <el-descriptions-item label="医保类型">{{ wsData.profile_summary.basic_info.insurance_type || '-' }}</el-descriptions-item>
                <el-descriptions-item label="联系电话">{{ selectedPatient.phone || '-' }}</el-descriptions-item>
                <el-descriptions-item label="家庭住址" :span="2">{{ wsData.profile_summary.basic_info.home_address || '-' }}</el-descriptions-item>
              </el-descriptions>
            </el-card>

            <!-- 诊断信息 -->
            <el-card shadow="hover" class="section-card">
              <template #header><span class="section-title">诊断信息</span></template>
              <el-descriptions :column="2" border size="small">
                <el-descriptions-item label="糖尿病分型">{{ wsData.profile_summary.diagnosis.diabetes_type || '-' }}</el-descriptions-item>
                <el-descriptions-item label="高血压分级">{{ wsData.profile_summary.diagnosis.hypertension_grade ? wsData.profile_summary.diagnosis.hypertension_grade + '级' : '-' }}</el-descriptions-item>
                <el-descriptions-item label="确诊日期">{{ wsData.profile_summary.diagnosis.diagnosis_date || '-' }}</el-descriptions-item>
                <el-descriptions-item label="确诊医院">{{ wsData.profile_summary.diagnosis.diagnosis_hospital || '-' }}</el-descriptions-item>
              </el-descriptions>
            </el-card>

            <!-- 生活方式 -->
            <el-card shadow="hover" class="section-card" v-if="wsData.profile_summary.lifestyle">
              <template #header><span class="section-title">生活方式</span></template>
              <div class="lifestyle-grid">
                <div class="lifestyle-item">
                  <span class="lifestyle-icon">🚬</span>
                  <span class="lifestyle-label">吸烟</span>
                  <el-tag :type="wsData.profile_summary.lifestyle.smoking === 'never' ? 'success' : 'danger'" size="small">
                    {{ smokingLabel(wsData.profile_summary.lifestyle.smoking) }}
                  </el-tag>
                </div>
                <div class="lifestyle-item">
                  <span class="lifestyle-icon">🍺</span>
                  <span class="lifestyle-label">饮酒</span>
                  <el-tag :type="wsData.profile_summary.lifestyle.drinking === 'never' ? 'success' : 'warning'" size="small">
                    {{ drinkingLabel(wsData.profile_summary.lifestyle.drinking) }}
                  </el-tag>
                </div>
                <div class="lifestyle-item">
                  <span class="lifestyle-icon">🏃</span>
                  <span class="lifestyle-label">运动</span>
                  <el-tag :type="wsData.profile_summary.lifestyle.exercise === '5+' ? 'success' : 'info'" size="small">
                    {{ wsData.profile_summary.lifestyle.exercise || '-' }}次/周
                  </el-tag>
                </div>
                <div class="lifestyle-item">
                  <span class="lifestyle-icon">🍲</span>
                  <span class="lifestyle-label">饮食</span>
                  <el-tag size="small">{{ dietLabel(wsData.profile_summary.lifestyle.diet) }}</el-tag>
                </div>
                <div class="lifestyle-item">
                  <span class="lifestyle-icon">😴</span>
                  <span class="lifestyle-label">睡眠</span>
                  <el-tag :type="wsData.profile_summary.lifestyle.sleep === 'good' ? 'success' : 'warning'" size="small">
                    {{ sleepLabel(wsData.profile_summary.lifestyle.sleep) }}
                  </el-tag>
                </div>
              </div>
            </el-card>

            <!-- 实验室基线 -->
            <el-card shadow="hover" class="section-card" v-if="wsData.profile_summary.lab_baseline">
              <template #header><span class="section-title">实验室基线</span></template>
              <el-descriptions :column="3" border size="small">
                <el-descriptions-item label="HbA1c">
                  <span :class="labClass(wsData.profile_summary.lab_baseline.hba1c, 4, 7)">
                    {{ wsData.profile_summary.lab_baseline.hba1c ?? '-' }} %
                  </span>
                </el-descriptions-item>
                <el-descriptions-item label="LDL-C">
                  <span :class="labClass(wsData.profile_summary.lab_baseline.ldl_c, 0, 3.4)">
                    {{ wsData.profile_summary.lab_baseline.ldl_c ?? '-' }} mmol/L
                  </span>
                </el-descriptions-item>
                <el-descriptions-item label="eGFR">
                  <span :class="labClass(wsData.profile_summary.lab_baseline.egfr, 60, 999)">
                    {{ wsData.profile_summary.lab_baseline.egfr ?? '-' }} mL/min
                  </span>
                </el-descriptions-item>
                <el-descriptions-item label="空腹血糖">{{ wsData.profile_summary.lab_baseline.fpg ?? '-' }} mmol/L</el-descriptions-item>
                <el-descriptions-item label="总胆固醇">{{ wsData.profile_summary.lab_baseline.tc ?? '-' }} mmol/L</el-descriptions-item>
                <el-descriptions-item label="肌酐">{{ wsData.profile_summary.lab_baseline.creatinine ?? '-' }} μmol/L</el-descriptions-item>
              </el-descriptions>
            </el-card>

            <div class="profile-link">
              <el-button type="primary" link @click="$router.push('/patient-profile?userId=' + selectedId)">
                查看完整档案 →
              </el-button>
            </div>
          </div>
        </template>

        <!-- ═══════ Tab 2: 监测 ═══════ -->
        <template v-if="activeTab === 'monitor' && wsData">
          <div class="stat-cards">
            <div class="stat-card blue">
              <div class="stat-card-top">最新血糖</div>
              <div class="stat-card-value">
                {{ wsData.latest_vitals.glucose.value ?? '--' }}
                <span class="unit">mmol/L</span>
                <span v-if="wsData.latest_vitals.glucose.trend === 'up'" class="trend-arrow up">↑</span>
                <span v-else-if="wsData.latest_vitals.glucose.trend === 'down'" class="trend-arrow down">↓</span>
                <span v-else class="trend-arrow stable">→</span>
              </div>
              <div class="stat-card-sub">{{ wsData.latest_vitals.glucose.time || '-' }}</div>
            </div>
            <div class="stat-card orange">
              <div class="stat-card-top">最新血压</div>
              <div class="stat-card-value">
                {{ wsData.latest_vitals.blood_pressure.systolic ?? '--' }}/{{ wsData.latest_vitals.blood_pressure.diastolic ?? '--' }}
                <span class="unit">mmHg</span>
              </div>
              <div class="stat-card-sub">心率 {{ wsData.latest_vitals.blood_pressure.heart_rate ?? '--' }} bpm</div>
            </div>
            <div class="stat-card green">
              <div class="stat-card-top">体重/BMI</div>
              <div class="stat-card-value">
                {{ wsData.latest_vitals.weight.value ?? '--' }}
                <span class="unit">kg</span>
              </div>
              <div class="stat-card-sub">BMI {{ wsData.latest_vitals.weight.bmi ?? '--' }}</div>
            </div>
            <div class="stat-card purple">
              <div class="stat-card-top">用药依从</div>
              <div class="stat-card-value">{{ wsData.latest_vitals.medication_adherence }}%</div>
              <el-progress :percentage="wsData.latest_vitals.medication_adherence"
                :show-text="false" :stroke-width="4"
                :color="wsData.latest_vitals.medication_adherence >= 80 ? '#10B981' : '#F59E0B'" />
            </div>
          </div>

          <el-row :gutter="16" class="monitor-content">
            <el-col :span="14">
              <el-card shadow="hover" class="chart-card">
                <template #header>
                  <div class="chart-header">
                    <span class="section-title">趋势图表</span>
                    <el-radio-group v-model="chartType" size="small">
                      <el-radio-button value="glucose">血糖</el-radio-button>
                      <el-radio-button value="bp">血压</el-radio-button>
                      <el-radio-button value="weight">体重</el-radio-button>
                    </el-radio-group>
                  </div>
                </template>
                <div ref="chartRef" class="chart-area"></div>
              </el-card>
            </el-col>
            <el-col :span="10">
              <el-card shadow="hover" class="record-card">
                <template #header><span class="section-title">最近记录</span></template>
                <el-table :data="recentRecords" size="small" max-height="320" stripe>
                  <el-table-column prop="time" label="时间" width="100" />
                  <el-table-column prop="value" label="数值" width="80">
                    <template #default="{ row }">
                      <span :class="{ 'abnormal-value': row.abnormal }">{{ row.value }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="typeLabel" label="类型" width="70">
                    <template #default="{ row }">
                      <el-tag size="small" :type="row.tagType">{{ row.typeLabel }}</el-tag>
                    </template>
                  </el-table-column>
                </el-table>
                <div class="record-actions">
                  <el-button type="primary" size="small" @click="showQuickInput = true">快速录入</el-button>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </template>

        <!-- ═══════ Tab 3: 预警 ═══════ -->
        <template v-if="activeTab === 'alert' && wsData">
          <div class="stat-cards">
            <div class="stat-card red">
              <div class="stat-card-top">未处理预警</div>
              <div class="stat-card-value alert-red">{{ wsData.alerts.unread_count }}</div>
            </div>
            <div class="stat-card orange">
              <div class="stat-card-top">本周新增</div>
              <div class="stat-card-value">{{ wsData.alerts.stats.week_new }}</div>
            </div>
            <div class="stat-card green">
              <div class="stat-card-top">已处理</div>
              <div class="stat-card-value">{{ wsData.alerts.stats.handled }}</div>
            </div>
            <div class="stat-card blue">
              <div class="stat-card-top">平均处理时长</div>
              <div class="stat-card-value">{{ wsData.alerts.stats.avg_handle_hours }}h</div>
            </div>
          </div>

          <!-- 筛选栏 -->
          <div class="alert-filters">
            <el-radio-group v-model="alertSeverityFilter" size="small">
              <el-radio-button value="">全部</el-radio-button>
              <el-radio-button value="critical">紧急</el-radio-button>
              <el-radio-button value="warning">警告</el-radio-button>
              <el-radio-button value="info">提示</el-radio-button>
            </el-radio-group>
            <el-radio-group v-model="alertStatusFilter" size="small" style="margin-left:16px">
              <el-radio-button value="">全部</el-radio-button>
              <el-radio-button value="unhandled">未处理</el-radio-button>
              <el-radio-button value="handled">已处理</el-radio-button>
            </el-radio-group>
          </div>

          <!-- 预警卡片列表 -->
          <div class="alert-list">
            <div v-for="a in filteredAlerts" :key="a.id" class="alert-card"
              :class="'severity-' + a.severity">
              <div class="alert-card-body">
                <div class="alert-card-left">
                  <el-tag :type="severityTagType(a.severity)" size="small">{{ severityLabel(a.severity) }}</el-tag>
                  <span class="alert-title">{{ a.title }}</span>
                  <span class="alert-time">{{ a.created_at }}</span>
                </div>
                <div class="alert-card-detail" v-if="a.message">
                  {{ a.message }}
                  <span v-if="a.trigger_value"> | 触发值: {{ a.trigger_value }}</span>
                  <span v-if="a.threshold"> / 阈值: {{ a.threshold }}</span>
                </div>
                <div v-if="a.is_handled" class="alert-handled-info">
                  <el-tag type="success" size="small">已处理</el-tag>
                  <span>{{ a.handled_by }}</span>
                  <span v-if="a.handled_note"> - {{ a.handled_note }}</span>
                </div>
              </div>
              <div class="alert-card-action" v-if="!a.is_handled">
                <el-button v-if="handlingAlertId !== a.id" type="primary" size="small" plain
                  @click="handlingAlertId = a.id">处理</el-button>
                <!-- 内联处理表单 -->
                <div v-else class="inline-handle-form">
                  <el-input v-model="handleForm.handled_by" placeholder="处理人" size="small" style="width:120px" />
                  <el-input v-model="handleForm.handled_note" placeholder="处理备注" size="small" style="width:200px;margin-left:8px" />
                  <el-button type="primary" size="small" @click="submitHandle(a.id)" :loading="handleLoading"
                    style="margin-left:8px">提交</el-button>
                  <el-button size="small" @click="handlingAlertId = null" style="margin-left:4px">取消</el-button>
                </div>
              </div>
            </div>
            <el-empty v-if="filteredAlerts.length === 0" description="暂无预警记录" :image-size="60" />
          </div>
        </template>

        <!-- ═══════ Tab 4: 评估 ═══════ -->
        <template v-if="activeTab === 'evaluation' && wsData">
          <div class="stat-cards">
            <div class="stat-card" :class="rateColorClass(wsData.evaluation.control_rates.glucose_rate)">
              <div class="stat-card-top">血糖达标率</div>
              <el-progress type="circle" :percentage="wsData.evaluation.control_rates.glucose_rate"
                :width="64" :stroke-width="5" :color="rateColor(wsData.evaluation.control_rates.glucose_rate)" />
            </div>
            <div class="stat-card" :class="rateColorClass(wsData.evaluation.control_rates.bp_rate)">
              <div class="stat-card-top">血压达标率</div>
              <el-progress type="circle" :percentage="wsData.evaluation.control_rates.bp_rate"
                :width="64" :stroke-width="5" :color="rateColor(wsData.evaluation.control_rates.bp_rate)" />
            </div>
            <div class="stat-card" :class="rateColorClass(wsData.evaluation.control_rates.medication_adherence)">
              <div class="stat-card-top">用药依从性</div>
              <el-progress type="circle" :percentage="wsData.evaluation.control_rates.medication_adherence"
                :width="64" :stroke-width="5" :color="rateColor(wsData.evaluation.control_rates.medication_adherence)" />
            </div>
            <div class="stat-card" :class="rateColorClass(wsData.evaluation.control_rates.overall_score)">
              <div class="stat-card-top">综合评分</div>
              <el-progress type="circle" :percentage="wsData.evaluation.control_rates.overall_score"
                :width="64" :stroke-width="5"
                :color="rateColor(wsData.evaluation.control_rates.overall_score)" />
            </div>
          </div>

          <el-row :gutter="16" class="eval-content">
            <el-col :span="16">
              <!-- 控制率趋势图 -->
              <el-card shadow="hover" class="chart-card" style="margin-bottom:16px">
                <template #header><span class="section-title">控制率趋势</span></template>
                <div ref="trendChartRef" class="chart-area"></div>
              </el-card>
              <!-- 风险雷达图 -->
              <el-card shadow="hover" class="chart-card">
                <template #header><span class="section-title">风险评估</span></template>
                <div ref="radarChartRef" class="chart-area"></div>
              </el-card>
            </el-col>
            <el-col :span="8">
              <!-- 并发症 -->
              <el-card shadow="hover" class="side-card">
                <template #header><span class="section-title">并发症</span></template>
                <div v-if="wsData.evaluation.complications.length === 0" class="no-data">暂无并发症记录</div>
                <div v-for="c in wsData.evaluation.complications" :key="c.id" class="compact-item">
                  <span>{{ c.name }}</span>
                  <el-tag :type="c.severity === 'severe' ? 'danger' : c.severity === 'moderate' ? 'warning' : 'info'" size="small">
                    {{ c.severity || '未评估' }}
                  </el-tag>
                  <el-tag :type="c.status === 'active' ? 'danger' : 'success'" size="small">{{ c.status }}</el-tag>
                </div>
              </el-card>
              <!-- 最近随访 -->
              <el-card shadow="hover" class="side-card" style="margin-top:16px">
                <template #header><span class="section-title">最近随访</span></template>
                <div v-if="wsData.recent_followups.length === 0" class="no-data">暂无随访记录</div>
                <div v-for="f in wsData.recent_followups" :key="f.id" class="compact-item">
                  <span>{{ f.visit_date }}</span>
                  <el-tag :type="f.assessment === 'good' ? 'success' : f.assessment === 'poor' ? 'danger' : 'info'" size="small">
                    {{ assessmentLabel(f.assessment) }}
                  </el-tag>
                  <span class="compact-sub">{{ f.visitor }}</span>
                </div>
              </el-card>
              <!-- 活跃干预方案 -->
              <el-card shadow="hover" class="side-card" style="margin-top:16px">
                <template #header><span class="section-title">干预方案</span></template>
                <div v-if="wsData.active_interventions.length === 0" class="no-data">暂无活跃方案</div>
                <div v-for="iv in wsData.active_interventions" :key="iv.id" class="compact-item">
                  <span>{{ iv.title }}</span>
                  <el-tag size="small">{{ iv.plan_type }}</el-tag>
                  <el-tag type="success" size="small">{{ iv.role }}</el-tag>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </template>
      </div>

      <!-- 底部操作栏 -->
      <div class="bottom-actions">
        <el-button type="primary" @click="showQuickInput = true">
          <el-icon><EditPen /></el-icon> 快速录入
        </el-button>
        <el-button @click="activeTab = 'alert'">
          <el-icon><Bell /></el-icon> 处理预警
          <el-badge v-if="wsData?.alerts?.unread_count" :value="wsData.alerts.unread_count"
            :max="99" class="badge-item" />
        </el-button>
        <el-button @click="generateReport" :loading="reportLoading">
          <el-icon><DataAnalysis /></el-icon> 生成评估
        </el-button>
        <el-button @click="triggerAI">
          <el-icon><Cpu /></el-icon> AI 分析
        </el-button>
      </div>
    </div>

    <!-- 未选择患者引导页 -->
    <div class="work-panel guide-panel" v-else>
      <el-empty description="请从左侧选择一位患者" :image-size="120">
        <template #description>
          <p style="color:#909399;font-size:15px">选择患者后，可在此一站式完成档案查看、数据监测、预警处理和效果评估</p>
        </template>
      </el-empty>
    </div>

    <!-- 快速录入弹窗 -->
    <el-dialog v-model="showQuickInput" title="快速录入" width="480px" destroy-on-close>
      <el-form :model="inputForm" label-width="80px">
        <el-form-item label="数据类型">
          <el-radio-group v-model="inputForm.type">
            <el-radio value="glucose">血糖</el-radio>
            <el-radio value="bp">血压</el-radio>
            <el-radio value="weight">体重</el-radio>
          </el-radio-group>
        </el-form-item>
        <template v-if="inputForm.type === 'glucose'">
          <el-form-item label="血糖值">
            <el-input-number v-model="inputForm.glucose_value" :min="1" :max="33" :precision="1" :step="0.1" />
            <span style="margin-left:8px">mmol/L</span>
          </el-form-item>
          <el-form-item label="测量类型">
            <el-select v-model="inputForm.glucose_type">
              <el-option label="空腹" value="fasting" />
              <el-option label="餐后" value="postprandial" />
              <el-option label="随机" value="random" />
            </el-select>
          </el-form-item>
        </template>
        <template v-if="inputForm.type === 'bp'">
          <el-form-item label="收缩压">
            <el-input-number v-model="inputForm.systolic" :min="60" :max="260" />
            <span style="margin-left:8px">mmHg</span>
          </el-form-item>
          <el-form-item label="舒张压">
            <el-input-number v-model="inputForm.diastolic" :min="30" :max="160" />
            <span style="margin-left:8px">mmHg</span>
          </el-form-item>
          <el-form-item label="心率">
            <el-input-number v-model="inputForm.heart_rate" :min="30" :max="200" />
            <span style="margin-left:8px">bpm</span>
          </el-form-item>
        </template>
        <template v-if="inputForm.type === 'weight'">
          <el-form-item label="体重">
            <el-input-number v-model="inputForm.weight_value" :min="20" :max="300" :precision="1" :step="0.1" />
            <span style="margin-left:8px">kg</span>
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showQuickInput = false">取消</el-button>
        <el-button type="primary" @click="submitQuickInput" :loading="inputLoading">录入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { Search, EditPen, Bell, DataAnalysis, Cpu } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { patientMgmtAPI, workstationAPI, alertAPI, healthAPI, evaluationAPI } from '@/api'
import * as echarts from 'echarts'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'

// ── 患者列表 ──
const searchKeyword = ref('')
const filterDisease = ref('')
const filterRisk = ref('')
const page = ref(1)
const pageSize = 20
const total = ref(0)
const patients = ref<any[]>([])
const listLoading = ref(false)
const selectedId = ref<number | null>(null)
const selectedPatient = ref<any>(null)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

let searchTimer: ReturnType<typeof setTimeout> | null = null
function debouncedSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { page.value = 1; loadPatients() }, 300)
}

async function loadPatients() {
  listLoading.value = true
  try {
    const params: any = { page: page.value, page_size: pageSize }
    if (searchKeyword.value) params.keyword = searchKeyword.value
    if (filterDisease.value) params.disease_type = filterDisease.value
    if (filterRisk.value) {
      // 后端暂不支持 risk_level 筛选，前端过滤
    }
    const res: any = await patientMgmtAPI.list(params)
    // 拦截器已 unwrap response.data, res = { data: [...], total, page, page_size }
    patients.value = res.data || []
    total.value = res.total || 0
  } catch {
    patients.value = []
  } finally {
    listLoading.value = false
  }
}

function selectPatient(p: any) {
  selectedId.value = p.id
  selectedPatient.value = p
  loadWorkstationData(p.id)
}

// ── 工作台数据 ──
const wsData = ref<any>(null)
const dataLoading = ref(false)
const activeTab = ref('profile')

async function loadWorkstationData(userId: number) {
  dataLoading.value = true
  try {
    const res: any = await workstationAPI.get(userId)
    // 拦截器 unwrap 后 res = { data: { profile_summary, latest_vitals, ... } }
    wsData.value = res.data || null
  } catch {
    wsData.value = null
    ElMessage.error('加载工作台数据失败')
  } finally {
    dataLoading.value = false
    nextTick(() => {
      if (activeTab.value === 'monitor') renderChart()
      if (activeTab.value === 'evaluation') { renderTrendChart(); renderRadarChart() }
    })
  }
}

// ── 监测 Tab：图表 ──
const chartType = ref('glucose')
const chartRef = ref<HTMLElement | null>(null)
let chartInstance: echarts.ECharts | null = null

function renderChart() {
  if (!chartRef.value || !wsData.value) return
  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(chartRef.value)

  const charts = wsData.value.health_charts
  let option: echarts.EChartsOption = {}

  if (chartType.value === 'glucose') {
    const data = charts.glucose_chart || []
    option = {
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: data.map((d: any) => d.date + ' ' + d.time) },
      yAxis: { type: 'value', name: 'mmol/L', min: 2 },
      series: [{
        data: data.map((d: any) => d.value),
        type: 'line', smooth: true, symbol: 'circle', symbolSize: 6,
        lineStyle: { color: '#F97316' },
        itemStyle: { color: '#F97316' },
        markArea: {
          silent: true,
          data: [[{ yAxis: 3.9, itemStyle: { color: 'rgba(16,185,129,0.08)' } }, { yAxis: 6.1 }]],
        },
      }],
      grid: { top: 30, bottom: 30, left: 50, right: 20 },
    }
  } else if (chartType.value === 'bp') {
    const data = charts.bp_chart || []
    option = {
      tooltip: { trigger: 'axis' },
      legend: { data: ['收缩压', '舒张压'], top: 0 },
      xAxis: { type: 'category', data: data.map((d: any) => d.date) },
      yAxis: { type: 'value', name: 'mmHg', min: 50 },
      series: [
        { name: '收缩压', data: data.map((d: any) => d.systolic), type: 'line', smooth: true, color: '#EF4444',
          markLine: { silent: true, data: [{ yAxis: 140, lineStyle: { color: '#EF4444', type: 'dashed' } }] } },
        { name: '舒张压', data: data.map((d: any) => d.diastolic), type: 'line', smooth: true, color: '#3B82F6',
          markLine: { silent: true, data: [{ yAxis: 90, lineStyle: { color: '#3B82F6', type: 'dashed' } }] } },
      ],
      grid: { top: 30, bottom: 30, left: 50, right: 20 },
    }
  } else {
    const data = charts.weight_chart || []
    option = {
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: data.map((d: any) => d.date) },
      yAxis: { type: 'value', name: 'kg' },
      series: [{
        data: data.map((d: any) => d.value),
        type: 'line', smooth: true, symbol: 'circle', symbolSize: 6,
        lineStyle: { color: '#10B981' },
        itemStyle: { color: '#10B981' },
      }],
      grid: { top: 30, bottom: 30, left: 50, right: 20 },
    }
  }
  chartInstance.setOption(option)
}

watch(chartType, () => nextTick(renderChart))
watch(activeTab, (tab) => {
  nextTick(() => {
    if (tab === 'monitor') renderChart()
    if (tab === 'evaluation') { renderTrendChart(); renderRadarChart() }
  })
})

const recentRecords = computed(() => {
  if (!wsData.value) return []
  const charts = wsData.value.health_charts
  if (chartType.value === 'glucose') {
    return (charts.glucose_chart || []).slice(-10).reverse().map((d: any) => ({
      time: d.date + ' ' + d.time,
      value: d.value + ' mmol/L',
      typeLabel: d.type === 'fasting' ? '空腹' : d.type === 'postprandial' ? '餐后' : '随机',
      tagType: d.type === 'fasting' ? 'primary' : 'warning',
      abnormal: d.value > 7.0 || d.value < 3.9,
    }))
  } else if (chartType.value === 'bp') {
    return (charts.bp_chart || []).slice(-10).reverse().map((d: any) => ({
      time: d.date,
      value: d.systolic + '/' + d.diastolic,
      typeLabel: '血压',
      tagType: 'primary',
      abnormal: d.systolic >= 140 || d.diastolic >= 90,
    }))
  } else {
    return (charts.weight_chart || []).slice(-10).reverse().map((d: any) => ({
      time: d.date,
      value: d.value + ' kg',
      typeLabel: 'BMI ' + (d.bmi || '-'),
      tagType: 'success',
      abnormal: false,
    }))
  }
})

// ── 评估 Tab：趋势图 + 雷达图 ──
const trendChartRef = ref<HTMLElement | null>(null)
const radarChartRef = ref<HTMLElement | null>(null)
let trendChartInstance: echarts.ECharts | null = null
let radarChartInstance: echarts.ECharts | null = null

function renderTrendChart() {
  if (!trendChartRef.value || !wsData.value) return
  if (trendChartInstance) trendChartInstance.dispose()
  trendChartInstance = echarts.init(trendChartRef.value)

  const trend = wsData.value.evaluation.trend || []
  trendChartInstance.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['综合', '血糖', '血压', '用药'], top: 0 },
    xAxis: { type: 'category', data: trend.map((d: any) => d.period_end) },
    yAxis: { type: 'value', name: '%', max: 100 },
    series: [
      { name: '综合', type: 'line', smooth: true, data: trend.map((d: any) => d.overall_score), areaStyle: { opacity: 0.1 }, color: '#8B5CF6' },
      { name: '血糖', type: 'line', smooth: true, data: trend.map((d: any) => d.glucose_rate), color: '#F59E0B' },
      { name: '血压', type: 'line', smooth: true, data: trend.map((d: any) => d.bp_rate), color: '#3B82F6' },
      { name: '用药', type: 'line', smooth: true, data: trend.map((d: any) => d.medication_adherence), color: '#10B981' },
    ],
    grid: { top: 30, bottom: 30, left: 50, right: 20 },
  })
}

function renderRadarChart() {
  if (!radarChartRef.value || !wsData.value) return
  if (radarChartInstance) radarChartInstance.dispose()
  radarChartInstance = echarts.init(radarChartRef.value)

  const ra = wsData.value.evaluation.risk_assessment || {}
  const indicators = [
    { name: '血糖', max: 100 },
    { name: '血压', max: 100 },
    { name: 'BMI', max: 100 },
    { name: '用药', max: 100 },
    { name: '并发症', max: 100 },
    { name: '随访', max: 100 },
    { name: '生活方式', max: 100 },
  ]
  const values = [ra.glucose || 0, ra.blood_pressure || 0, ra.bmi || 0, ra.medication || 0,
    ra.complications || 0, ra.followup || 0, ra.lifestyle || 0]

  radarChartInstance.setOption({
    radar: { indicator: indicators, radius: '65%' },
    series: [{
      type: 'radar',
      data: [{
        value: values,
        name: '风险评估',
        areaStyle: { color: 'rgba(64,158,255,0.15)' },
        lineStyle: { color: '#F97316' },
        itemStyle: { color: '#F97316' },
      }],
    }],
  })
}

// ── 预警 Tab ──
const alertSeverityFilter = ref('')
const alertStatusFilter = ref('')
const handlingAlertId = ref<number | null>(null)
const handleForm = reactive({ handled_by: '', handled_note: '' })
const handleLoading = ref(false)

const filteredAlerts = computed(() => {
  if (!wsData.value) return []
  let list = wsData.value.alerts.items || []
  if (alertSeverityFilter.value) list = list.filter((a: any) => a.severity === alertSeverityFilter.value)
  if (alertStatusFilter.value === 'handled') list = list.filter((a: any) => a.is_handled)
  if (alertStatusFilter.value === 'unhandled') list = list.filter((a: any) => !a.is_handled)
  return list
})

async function submitHandle(alertId: number) {
  if (!handleForm.handled_by) { ElMessage.warning('请输入处理人'); return }
  handleLoading.value = true
  try {
    await alertAPI.handle(alertId, { handled_by: handleForm.handled_by, handled_note: handleForm.handled_note })
    ElMessage.success('处理成功')
    handlingAlertId.value = null
    handleForm.handled_by = ''
    handleForm.handled_note = ''
    // 局部刷新预警数据
    if (selectedId.value) loadWorkstationData(selectedId.value)
  } catch {
    ElMessage.error('处理失败')
  } finally {
    handleLoading.value = false
  }
}

// ── 快速录入 ──
const showQuickInput = ref(false)
const inputLoading = ref(false)
const inputForm = reactive({
  type: 'glucose',
  glucose_value: 5.5,
  glucose_type: 'fasting',
  systolic: 120,
  diastolic: 80,
  heart_rate: 72,
  weight_value: 65,
})

async function submitQuickInput() {
  if (!selectedId.value) return
  inputLoading.value = true
  try {
    if (inputForm.type === 'glucose') {
      await healthAPI.addBloodGlucose({
        user_id: selectedId.value,
        value: inputForm.glucose_value,
        measurement_type: inputForm.glucose_type,
        measured_at: new Date().toISOString(),
      })
    } else if (inputForm.type === 'bp') {
      await healthAPI.addBloodPressure({
        user_id: selectedId.value,
        systolic: inputForm.systolic,
        diastolic: inputForm.diastolic,
        heart_rate: inputForm.heart_rate,
        measured_at: new Date().toISOString(),
      })
    } else {
      await healthAPI.addWeight({
        user_id: selectedId.value,
        value: inputForm.weight_value,
        measured_at: new Date().toISOString(),
      })
    }
    ElMessage.success('录入成功')
    showQuickInput.value = false
    loadWorkstationData(selectedId.value)
  } catch {
    ElMessage.error('录入失败')
  } finally {
    inputLoading.value = false
  }
}

// ── 底部操作 ──
const reportLoading = ref(false)
async function generateReport() {
  if (!selectedId.value) return
  reportLoading.value = true
  try {
    await evaluationAPI.generateControlRate(selectedId.value)
    ElMessage.success('评估报告已生成')
    loadWorkstationData(selectedId.value)
    activeTab.value = 'evaluation'
  } catch {
    ElMessage.error('生成失败')
  } finally {
    reportLoading.value = false
  }
}

function triggerAI() {
  // 触发全局AI助手悬浮球
  const event = new CustomEvent('open-ai-chat', {
    detail: { context: `患者: ${selectedPatient.value?.name}, ID: ${selectedId.value}` }
  })
  window.dispatchEvent(event)
}

// ── 辅助函数 ──
function diseaseLabel(d: string) {
  const map: Record<string, string> = { diabetes: '糖尿病', hypertension: '高血压', both: '合并', chd: '冠心病', copd: 'COPD' }
  return map[d] || d
}
function levelLabel(l: string | null) {
  const map: Record<string, string> = { low: '一级', medium: '二级', high: '三级', critical: '特级' }
  return l ? (map[l] || l) : '-'
}
function smokingLabel(s: string) {
  const map: Record<string, string> = { never: '从不', current: '吸烟', quit: '已戒', unknown: '未知' }
  return map[s] || s
}
function drinkingLabel(s: string) {
  const map: Record<string, string> = { never: '从不', occasional: '偶尔', regular: '经常', quit: '已戒', unknown: '未知' }
  return map[s] || s
}
function dietLabel(s: string) {
  const map: Record<string, string> = { light: '清淡', salty: '偏咸', sweet: '偏甜', oily: '偏油', mixed: '混合', unknown: '未知' }
  return map[s] || s
}
function sleepLabel(s: string) {
  const map: Record<string, string> = { good: '良好', fair: '一般', poor: '较差', unknown: '未知' }
  return map[s] || s
}
function assessmentLabel(a: string) {
  const map: Record<string, string> = { good: '良好', fair: '一般', poor: '较差' }
  return map[a] || a || '-'
}
function severityLabel(s: string) {
  const map: Record<string, string> = { critical: '紧急', warning: '警告', info: '提示' }
  return map[s] || s
}
function severityTagType(s: string) {
  const map: Record<string, string> = { critical: 'danger', warning: 'warning', info: '' }
  return map[s] || 'info'
}
function labClass(val: number | null, low: number, high: number) {
  if (val == null) return ''
  return val >= low && val <= high ? 'lab-normal' : 'lab-abnormal'
}
function rateColor(rate: number) {
  if (rate >= 80) return '#10B981'
  if (rate >= 60) return '#F59E0B'
  return '#EF4444'
}
function rateColorClass(rate: number) {
  if (rate >= 80) return 'green'
  if (rate >= 60) return 'orange'
  return 'red'
}

// ── 窗口 resize 处理 ──
function handleResize() {
  chartInstance?.resize()
  trendChartInstance?.resize()
  radarChartInstance?.resize()
}

// ── Auto filter ──
const { applied: hwApplied } = useRouteAutoFilter({
  keyword: (v) => { searchKeyword.value = v },
  tab: (v) => { activeTab.value = v },
  disease: (v) => { filterDisease.value = v },
}, {
  onApplied: () => loadPatients(),
})

onMounted(() => {
  if (!hwApplied.value) loadPatients()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
  trendChartInstance?.dispose()
  radarChartInstance?.dispose()
})
</script>

<style scoped>
.workstation-container {
  display: flex;
  height: calc(100vh - 120px);
  background: #F0F2F5;
  gap: 16px;
  padding: 0;
}

/* ── 左侧患者列表 ── */
.patient-sidebar {
  width: 280px;
  min-width: 280px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.sidebar-header {
  padding: 16px 16px 8px;
  border-bottom: 1px solid #f0f0f0;
}
.sidebar-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.sidebar-filters {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
}
.sidebar-filters .el-input,
.sidebar-filters .el-select {
  width: 100%;
}
.patient-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}
.patient-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 4px;
  border-left: 3px solid transparent;
}
.patient-item:hover {
  background: #f5f7fa;
  box-shadow: 0 1px 4px rgba(0,0,0,0.05);
}
.patient-item.active {
  background: #FFF7ED;
  border-left-color: #F97316;
}
.patient-item-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.patient-name {
  font-weight: 600;
  font-size: 14px;
  color: #303133;
}
.patient-item-meta {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}
.sidebar-pagination {
  padding: 10px 16px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.page-info {
  font-size: 12px;
  color: #909399;
}

/* ── 右侧工作面板 ── */
.work-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
}
.guide-panel {
  justify-content: center;
  align-items: center;
}

/* 患者概览条 */
.patient-banner {
  padding: 14px 20px;
  background: linear-gradient(135deg, #f8faff 0%, #eef3ff 100%);
  border-bottom: 1px solid #e8ecf4;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.banner-name {
  font-size: 18px;
  font-weight: 700;
  color: #303133;
  margin-right: 12px;
}
.banner-meta {
  color: #606266;
  margin-right: 8px;
}
.banner-info {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
}

/* Tab */
.work-tabs {
  padding: 0 20px;
}
.work-tabs :deep(.el-tabs__header) {
  margin-bottom: 0;
}

/* 主内容 */
.tab-content {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}

/* ── 统计卡片 ── */
.stat-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.04);
  border-top: 3px solid #ddd;
  transition: transform 0.2s, box-shadow 0.2s;
}
.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}
.stat-card.blue { border-top-color: #F97316; }
.stat-card.orange { border-top-color: #E6A23C; }
.stat-card.purple { border-top-color: #8B5CF6; }
.stat-card.green { border-top-color: #10B981; }
.stat-card.red { border-top-color: #EF4444; }

.stat-card-top {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}
.stat-card-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
}
.stat-card-value.alert-red { color: #EF4444; }
.stat-card-sub {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
.stat-card-tags {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}
.unit {
  font-size: 13px;
  font-weight: 400;
  color: #909399;
}
.trend-arrow { font-size: 16px; margin-left: 4px; }
.trend-arrow.up { color: #EF4444; }
.trend-arrow.down { color: #10B981; }
.trend-arrow.stable { color: #909399; }

/* 档案 */
.profile-sections { display: flex; flex-direction: column; gap: 12px; }
.section-card { border-radius: 10px; }
.section-title { font-weight: 600; font-size: 14px; color: #303133; }

.lifestyle-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
}
.lifestyle-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.lifestyle-icon { font-size: 24px; }
.lifestyle-label { font-size: 12px; color: #909399; }

.lab-normal { color: #10B981; font-weight: 600; }
.lab-abnormal { color: #EF4444; font-weight: 600; }

.profile-link { text-align: right; margin-top: 8px; }

/* 监测 */
.monitor-content { margin-top: 0; }
.chart-card { border-radius: 10px; }
.chart-area { height: 280px; }
.chart-header { display: flex; justify-content: space-between; align-items: center; }
.record-card { border-radius: 10px; }
.record-actions { padding: 12px 0 0; text-align: center; }
.abnormal-value { color: #EF4444; font-weight: 600; }

/* 预警 */
.alert-filters { margin-bottom: 12px; display: flex; align-items: center; }
.alert-list { display: flex; flex-direction: column; gap: 8px; }
.alert-card {
  background: #fff;
  border-radius: 10px;
  padding: 14px 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
  border-left: 5px solid #ddd;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}
.alert-card.severity-critical { border-left-color: #EF4444; }
.alert-card.severity-warning { border-left-color: #F59E0B; }
.alert-card.severity-info { border-left-color: #6366F1; }

.alert-card-body { flex: 1; }
.alert-card-left { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.alert-title { font-weight: 600; font-size: 14px; color: #303133; }
.alert-time { font-size: 12px; color: #909399; }
.alert-card-detail { font-size: 13px; color: #606266; margin-top: 6px; }
.alert-handled-info { margin-top: 6px; font-size: 12px; color: #909399; display: flex; gap: 8px; align-items: center; }
.alert-card-action { display: flex; align-items: flex-start; }
.inline-handle-form { display: flex; align-items: center; flex-wrap: wrap; }

/* 评估 */
.eval-content { margin-top: 0; }
.side-card { border-radius: 10px; }
.compact-item {
  padding: 8px 0;
  border-bottom: 1px solid #f5f5f5;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}
.compact-item:last-child { border-bottom: none; }
.compact-sub { color: #909399; font-size: 12px; }
.no-data { color: #c0c4cc; font-size: 13px; text-align: center; padding: 12px 0; }

/* 底部操作栏 */
.bottom-actions {
  padding: 12px 20px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  gap: 12px;
  background: #fafbfc;
  border-radius: 0 0 12px 12px;
}
.badge-item { margin-left: 6px; }
</style>
