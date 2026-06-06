<template>
  <div class="workstation">
    <!-- ===== 左栏：任务列表 ===== -->
    <div class="panel panel-left">
      <div class="panel-header">
        <span class="panel-title">随访任务</span>
        <el-badge :value="pendingCount" :hidden="!pendingCount" type="danger" />
        <span class="header-stat">{{ taskList.length }}项</span>
      </div>

      <!-- 搜索 + 筛选 -->
      <div class="filter-bar">
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          size="small"
          range-separator="~"
          start-placeholder="开始"
          end-placeholder="结束"
          value-format="YYYY-MM-DD"
          :shortcuts="dateShortcuts"
          clearable
          style="width: 100%;"
          @change="loadTasks"
        />
        <el-radio-group v-model="sourceFilter" size="small" @change="loadTasks">
          <el-radio-button v-for="opt in sourceOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</el-radio-button>
        </el-radio-group>
        <el-input
          v-model="keyword"
          placeholder="搜索患者"
          clearable
          size="small"
          :prefix-icon="Search"
          @input="loadTasks"
        />
        <el-radio-group v-model="statusFilter" size="small" @change="loadTasks">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="待处理">待处理</el-radio-button>
          <el-radio-button value="已完成">已完成</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 任务列表 -->
      <div class="task-scroll">
        <div
          v-for="task in taskList"
          :key="task.id"
          class="task-item"
          :class="{ active: selectedTask?.id === task.id, completed: task.status === '已完成' }"
          @click="selectTask(task)"
        >
          <div class="task-row">
            <div class="task-name-group">
              <span class="patient-name">{{ task.patientName }}</span>
              <el-tag
                v-if="task.encounterType"
                size="small"
                :type="sourceTagType(task.encounterType)"
                effect="plain"
                class="tag-mini"
              >{{ sourceLabel(task.encounterType) }}</el-tag>
            </div>
            <el-tag :type="riskTagType(task.priority)" size="small" effect="dark" round class="tag-mini">
              {{ task.priority }}
            </el-tag>
          </div>
          <div class="task-meta">
            <span v-if="task.disease" class="meta-chip meta-disease">
              <el-icon :size="11"><FirstAidKit /></el-icon>{{ diseaseLabel(task.disease) }}
            </span>
            <span v-if="task.phone" class="meta-chip meta-phone">
              <el-icon :size="11"><Phone /></el-icon>{{ task.phone }}
            </span>
          </div>
          <div class="task-row">
            <el-tag :type="task.status === '已完成' ? 'success' : 'warning'" size="small" class="tag-mini">
              {{ task.status }}
            </el-tag>
            <span class="task-time">{{ task.scheduledDate }} {{ task.scheduledTime || task.type }}</span>
          </div>
        </div>

        <el-empty v-if="taskList.length === 0" description="暂无任务" :image-size="60" />
      </div>
    </div>

    <!-- ===== 中栏：患者上下文 ===== -->
    <div class="panel panel-center">
      <template v-if="selectedTask && patientCtx">
        <!-- 患者信息卡 -->
        <div class="patient-card">
          <el-avatar :size="40" class="patient-avatar">
            {{ patientCtx.patient.name?.charAt(0) }}
          </el-avatar>
          <div class="patient-card-body">
            <div class="patient-card-top">
              <span class="patient-card-name">{{ patientCtx.patient.name }}</span>
              <el-tag v-if="patientCtx.patient.gender" size="small" :type="patientCtx.patient.gender === '男' ? 'primary' : 'danger'" effect="plain" class="tag-mini">
                {{ patientCtx.patient.gender }}
              </el-tag>
              <span v-if="patientCtx.patient.age" class="patient-age">{{ patientCtx.patient.age }}岁</span>
              <el-tag v-if="patientCtx.patient.diseaseType" size="small" type="warning" effect="dark" class="tag-mini">
                {{ diseaseLabel(patientCtx.patient.diseaseType) }}
              </el-tag>
              <el-tag v-if="patientCtx.patient.riskLevel" size="small"
                :type="riskTagType(riskLevelLabel(patientCtx.patient.riskLevel))" effect="dark" class="tag-mini">
                {{ riskLevelLabel(patientCtx.patient.riskLevel) }}风险
              </el-tag>
            </div>
            <div class="patient-card-bottom">
              <span v-if="patientCtx.patient.phone" class="patient-detail">
                <el-icon :size="12" color="#F97316"><Phone /></el-icon>{{ patientCtx.patient.phone }}
              </span>
              <span v-if="patientCtx.profile?.managingDoctor" class="patient-detail">
                <el-icon :size="12" color="#67c23a"><User /></el-icon>{{ patientCtx.profile.managingDoctor }}
              </span>
              <span v-if="patientCtx.profile?.insuranceType" class="patient-detail">
                <el-icon :size="12" color="#e6a23c"><Wallet /></el-icon>{{ patientCtx.profile.insuranceType }}
              </span>
              <span v-if="patientCtx.profile?.diagnosisDate" class="patient-detail">
                <el-icon :size="12" color="#909399"><Calendar /></el-icon>确诊 {{ patientCtx.profile.diagnosisDate }}
              </span>
            </div>
          </div>
          <!-- 统计小数字 -->
          <div class="patient-stats-mini">
            <div class="stat-num">
              <span class="stat-val">{{ patientCtx.stats?.totalFollowups || 0 }}</span>
              <span class="stat-lbl">随访</span>
            </div>
            <div class="stat-num">
              <span class="stat-val">{{ patientCtx.stats?.activeMedications || 0 }}</span>
              <span class="stat-lbl">用药</span>
            </div>
          </div>
        </div>

        <!-- 随访助手进度条 -->
        <div class="guide-progress-bar" :class="{ 'guide-extracting': realtimeExtracting }">
          <div class="guide-header">
            <el-icon :size="14" color="#F97316"><MagicStick /></el-icon>
            <span class="guide-title">随访助手</span>
            <el-icon v-if="realtimeExtracting" class="is-loading" :size="12" color="#F97316" style="margin-left:4px"><Loading /></el-icon>
            <span class="guide-step-text">{{ guideStepLabel }}</span>
          </div>
          <div class="guide-steps">
            <div
              v-for="(s, i) in guideSteps"
              :key="i"
              class="guide-step"
              :class="{
                done: stepCompleted[i],
                current: i === currentGuideStep && !stepCompleted[i],
                future: !stepCompleted[i] && i !== currentGuideStep,
                flash: recentlyChangedSteps.has(i),
                selected: activeGuideStep === i,
              }"
              @click="toggleGuideStep(i)"
            >
              <div class="guide-dot">
                <el-icon v-if="stepCompleted[i]" :size="10"><Check /></el-icon>
                <span v-else>{{ i + 1 }}</span>
              </div>
              <span class="guide-step-name">{{ s.name }}</span>
            </div>
            <div class="guide-line">
              <div class="guide-line-fill" :style="{ width: guideProgress + '%' }"></div>
            </div>
          </div>
          <!-- 实时检测通知 -->
          <TransitionGroup name="detect-notify" tag="div" class="detect-notifications">
            <div v-for="n in realtimeNotifications" :key="n.id" class="detect-badge" :class="'detect-' + n.type">
              <el-icon :size="11"><CircleCheck /></el-icon>
              <span>{{ n.text }}</span>
            </div>
          </TransitionGroup>
          <div class="guide-hint">
            <el-icon :size="12" color="#e6a23c"><InfoFilled /></el-icon>
            <span>{{ guideHintText }}</span>
          </div>

          <!-- 步骤详情面板：点击节点展开 -->
          <Transition name="guide-detail">
            <div v-if="activeGuideStep !== null" class="guide-detail-panel">
              <!-- 0: 确认身份 -->
              <template v-if="activeGuideStep === 0">
                <div class="gd-title">患者身份信息</div>
                <div class="gd-grid">
                  <div class="gd-item"><span class="gd-label">姓名</span><span class="gd-val">{{ patientCtx.patient.name }}</span></div>
                  <div class="gd-item"><span class="gd-label">性别</span><span class="gd-val">{{ patientCtx.patient.gender || '-' }}</span></div>
                  <div class="gd-item"><span class="gd-label">年龄</span><span class="gd-val">{{ patientCtx.patient.age ? patientCtx.patient.age + '岁' : '-' }}</span></div>
                  <div class="gd-item"><span class="gd-label">电话</span><span class="gd-val">{{ patientCtx.patient.phone || '-' }}</span></div>
                  <div class="gd-item"><span class="gd-label">病种</span><span class="gd-val">{{ diseaseLabel(patientCtx.patient.diseaseType) || '-' }}</span></div>
                  <div class="gd-item" v-if="patientCtx.profile?.diagnosisDate"><span class="gd-label">确诊日期</span><span class="gd-val">{{ patientCtx.profile.diagnosisDate }}</span></div>
                  <div class="gd-item" v-if="patientCtx.profile?.managingDoctor"><span class="gd-label">管理医生</span><span class="gd-val">{{ patientCtx.profile.managingDoctor }}</span></div>
                  <div class="gd-item" v-if="patientCtx.profile?.insuranceType"><span class="gd-label">医保</span><span class="gd-val">{{ patientCtx.profile.insuranceType }}</span></div>
                </div>
              </template>

              <!-- 1: 生命体征 -->
              <template v-else-if="activeGuideStep === 1">
                <div class="gd-title">近期监测数据</div>
                <div v-if="patientCtx.recentHealth?.bloodPressure?.length" class="gd-sub">
                  <div class="gd-sub-title"><span class="hd-dot" style="background:#f56c6c"></span>血压</div>
                  <div v-for="(b, bi) in patientCtx.recentHealth.bloodPressure.slice(0, 5)" :key="'bp'+bi" class="gd-data-row">
                    <span class="gd-time">{{ b.time }}</span>
                    <span class="gd-val" :class="bpClass(b.systolic)">{{ b.systolic }}/{{ b.diastolic }} mmHg</span>
                    <span v-if="b.heartRate" class="gd-extra">{{ b.heartRate }}bpm</span>
                  </div>
                </div>
                <div v-if="patientCtx.recentHealth?.glucose?.length" class="gd-sub">
                  <div class="gd-sub-title"><span class="hd-dot" style="background:#e6a23c"></span>血糖</div>
                  <div v-for="(g, gi) in patientCtx.recentHealth.glucose.slice(0, 5)" :key="'gl'+gi" class="gd-data-row">
                    <span class="gd-time">{{ g.time }}</span>
                    <span class="gd-val" :class="glucoseClass(g.value)">{{ g.value }} mmol/L</span>
                    <span class="gd-extra">{{ glucoseTypeLabel(g.type) }}</span>
                  </div>
                </div>
                <div class="gd-form-hint">
                  <el-icon :size="11" color="#F97316"><Right /></el-icon>
                  当前表单: 收缩压 {{ form.systolic || '-' }}, 舒张压 {{ form.diastolic || '-' }}, 血糖 {{ form.glucose || '-' }}
                </div>
              </template>

              <!-- 2: 症状评估 -->
              <template v-else-if="activeGuideStep === 2">
                <div class="gd-title">症状评估</div>
                <div v-if="patientCtx.lastFollowup?.vitalSigns" class="gd-sub">
                  <div class="gd-sub-title">上次随访记录的生命体征</div>
                  <div class="gd-grid">
                    <div class="gd-item" v-if="patientCtx.lastFollowup.vitalSigns.blood_pressure">
                      <span class="gd-label">血压</span><span class="gd-val">{{ patientCtx.lastFollowup.vitalSigns.blood_pressure }}</span>
                    </div>
                    <div class="gd-item" v-if="patientCtx.lastFollowup.vitalSigns.glucose">
                      <span class="gd-label">血糖</span><span class="gd-val">{{ patientCtx.lastFollowup.vitalSigns.glucose }} mmol/L</span>
                    </div>
                  </div>
                </div>
                <div class="gd-form-hint">
                  <el-icon :size="11" color="#F97316"><Right /></el-icon>
                  已选症状: {{ form.symptoms.length > 0 ? form.symptoms.join('、') : '暂无' }}
                </div>
              </template>

              <!-- 3: 生活方式 -->
              <template v-else-if="activeGuideStep === 3">
                <div class="gd-title">生活方式</div>
                <div class="gd-grid">
                  <div class="gd-item"><span class="gd-label">吸烟</span><span class="gd-val">{{ smokingLabel(form.smoking) }}</span></div>
                  <div class="gd-item"><span class="gd-label">饮酒</span><span class="gd-val">{{ drinkingLabel(form.drinking) }}</span></div>
                  <div class="gd-item"><span class="gd-label">运动</span><span class="gd-val">{{ exerciseLabel(form.exercise) }}</span></div>
                  <div class="gd-item"><span class="gd-label">饮食评分</span><span class="gd-val">{{ form.dietScore }}/5</span></div>
                  <div class="gd-item"><span class="gd-label">睡眠评分</span><span class="gd-val">{{ form.sleepScore }}/5</span></div>
                </div>
                <div class="gd-form-hint">
                  <el-icon :size="11" color="#e6a23c"><InfoFilled /></el-icon>
                  请询问患者近期的吸烟、饮酒、运动、饮食、睡眠情况
                </div>
              </template>

              <!-- 4: 用药情况 -->
              <template v-else-if="activeGuideStep === 4">
                <div class="gd-title">当前用药方案</div>
                <div v-if="patientCtx.medications?.length" class="gd-sub">
                  <div v-for="med in patientCtx.medications" :key="med.id" class="gd-med-item">
                    <span class="gd-med-name">{{ med.name }}</span>
                    <span class="gd-med-dosage">{{ med.dosage }}</span>
                    <span class="gd-med-freq">{{ med.frequency }}</span>
                    <el-tag v-if="med.purpose" size="small" type="info" effect="plain" class="tag-mini">{{ med.purpose }}</el-tag>
                  </div>
                </div>
                <div v-else class="gd-empty">暂无用药记录</div>
                <div class="gd-form-hint">
                  <el-icon :size="11" color="#F97316"><Right /></el-icon>
                  依从性: {{ medAdherenceLabel(form.medAdherence) }}
                  {{ form.sideEffects ? '，副作用: ' + form.sideEffects : '' }}
                </div>
              </template>

              <!-- 5: 综合评估 -->
              <template v-else-if="activeGuideStep === 5">
                <div class="gd-title">综合评估</div>
                <div class="gd-grid">
                  <div class="gd-item"><span class="gd-label">病情</span><span class="gd-val">{{ assessmentLabel(form.assessment) }}</span></div>
                  <div class="gd-item"><span class="gd-label">转诊</span><span class="gd-val">{{ referralLabel(form.referral) }}</span></div>
                  <div class="gd-item" v-if="form.nextFollowDate"><span class="gd-label">下次随访</span><span class="gd-val">{{ form.nextFollowDate }}</span></div>
                </div>
                <div v-if="patientCtx.lastFollowup" class="gd-sub">
                  <div class="gd-sub-title">上次评估</div>
                  <div class="gd-grid">
                    <div class="gd-item"><span class="gd-label">日期</span><span class="gd-val">{{ patientCtx.lastFollowup.visitDate }}</span></div>
                    <div class="gd-item"><span class="gd-label">评估</span><span class="gd-val">{{ assessmentLabel(patientCtx.lastFollowup.assessment) }}</span></div>
                  </div>
                  <div v-if="patientCtx.lastFollowup.notes" class="gd-notes">{{ patientCtx.lastFollowup.notes }}</div>
                </div>
                <div v-if="form.notes" class="gd-form-hint">
                  <el-icon :size="11" color="#F97316"><Right /></el-icon>
                  备注: {{ form.notes }}
                </div>
              </template>
            </div>
          </Transition>
        </div>

        <!-- 最近健康数据（血糖+血压） -->
        <div class="section-block" v-if="patientCtx.recentHealth?.glucose?.length || patientCtx.recentHealth?.bloodPressure?.length">
          <div class="section-title">
            <el-icon :size="13" color="#F97316"><TrendCharts /></el-icon> 近期监测
          </div>
          <div class="health-data-grid">
            <!-- 血糖 -->
            <div v-if="patientCtx.recentHealth.glucose?.length" class="health-col">
              <div class="health-col-title">
                <span class="hd-dot" style="background:#e6a23c"></span>血糖 (mmol/L)
              </div>
              <div v-for="(g, gi) in patientCtx.recentHealth.glucose" :key="'g'+gi" class="hd-row">
                <span class="hd-time">{{ g.time }}</span>
                <span class="hd-value" :class="glucoseClass(g.value)">{{ g.value }}</span>
                <span class="hd-type">{{ glucoseTypeLabel(g.type) }}</span>
              </div>
            </div>
            <!-- 血压 -->
            <div v-if="patientCtx.recentHealth.bloodPressure?.length" class="health-col">
              <div class="health-col-title">
                <span class="hd-dot" style="background:#f56c6c"></span>血压 (mmHg)
              </div>
              <div v-for="(b, bi) in patientCtx.recentHealth.bloodPressure" :key="'b'+bi" class="hd-row">
                <span class="hd-time">{{ b.time }}</span>
                <span class="hd-value" :class="bpClass(b.systolic)">{{ b.systolic }}/{{ b.diastolic }}</span>
                <span v-if="b.heartRate" class="hd-hr">{{ b.heartRate }}bpm</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 当前用药 -->
        <div class="section-block" v-if="patientCtx.medications?.length">
          <div class="section-title">
            <el-icon :size="13" color="#67c23a"><Memo /></el-icon> 当前用药
            <el-tag size="small" type="success" effect="plain" class="tag-mini" style="margin-left:4px">
              {{ patientCtx.medications.length }}种
            </el-tag>
          </div>
          <div class="med-list">
            <div v-for="med in patientCtx.medications" :key="med.id" class="med-item">
              <span class="med-name">{{ med.name }}</span>
              <span class="med-dosage" v-if="med.dosage">{{ med.dosage }}</span>
              <span class="med-freq" v-if="med.frequency">{{ med.frequency }}</span>
              <el-tag v-if="med.purpose" size="small" type="info" effect="plain" class="tag-mini">{{ med.purpose }}</el-tag>
            </div>
          </div>
        </div>

        <!-- 上次随访摘要 -->
        <div class="section-block" v-if="patientCtx.lastFollowup">
          <div class="section-title">
            <el-icon :size="13" color="#909399"><Document /></el-icon> 上次随访
          </div>
          <div class="last-followup">
            <div class="lf-row">
              <span class="lf-date">{{ patientCtx.lastFollowup.visitDate }}</span>
              <el-tag size="small" type="info" effect="dark" class="tag-mini">{{ visitTypeLabel(patientCtx.lastFollowup.visitType) }}</el-tag>
              <el-tag v-if="patientCtx.lastFollowup.assessment"
                size="small" :type="assessmentTagType(patientCtx.lastFollowup.assessment)" effect="dark" class="tag-mini">
                {{ assessmentLabel(patientCtx.lastFollowup.assessment) }}
              </el-tag>
              <span v-if="patientCtx.lastFollowup.visitor" class="lf-visitor">
                <el-icon :size="11"><User /></el-icon>{{ patientCtx.lastFollowup.visitor }}
              </span>
            </div>
            <div class="lf-vitals" v-if="patientCtx.lastFollowup.vitalSigns">
              <span v-if="patientCtx.lastFollowup.vitalSigns.blood_pressure" class="vital-chip vital-bp">
                <el-icon :size="11"><Odometer /></el-icon>{{ patientCtx.lastFollowup.vitalSigns.blood_pressure }}
              </span>
              <span v-if="patientCtx.lastFollowup.vitalSigns.glucose" class="vital-chip vital-glucose">
                <el-icon :size="11"><Coin /></el-icon>{{ patientCtx.lastFollowup.vitalSigns.glucose }} mmol/L
              </span>
              <span v-if="patientCtx.lastFollowup.vitalSigns.weight" class="vital-chip vital-weight">
                {{ patientCtx.lastFollowup.vitalSigns.weight }} kg
              </span>
            </div>
            <div class="lf-notes" v-if="patientCtx.lastFollowup.notes">{{ patientCtx.lastFollowup.notes }}</div>
          </div>
        </div>

        <!-- 随访历史（折叠） -->
        <div class="section-block" v-if="patientCtx.followupHistory?.length > 1">
          <div class="section-title clickable" @click="showHistory = !showHistory">
            <el-icon :size="13" color="#606266"><Tickets /></el-icon> 历史随访 ({{ patientCtx.followupHistory.length }})
            <el-icon :size="12" style="margin-left:auto" :class="{ 'rotate-180': showHistory }"><ArrowDown /></el-icon>
          </div>
          <div v-if="showHistory" class="history-list">
            <div v-for="rec in patientCtx.followupHistory.slice(1)" :key="rec.id" class="history-item">
              <span class="hi-date">{{ rec.visitDate }}</span>
              <el-tag size="small" :type="assessmentTagType(rec.assessment)" class="tag-mini">{{ assessmentLabel(rec.assessment) }}</el-tag>
              <span class="hi-type">{{ visitTypeLabel(rec.visitType) }}</span>
              <span v-if="rec.visitor" class="hi-visitor">{{ rec.visitor }}</span>
            </div>
          </div>
        </div>

        <!-- 通话面板（电话随访时显示） -->
        <div class="section-block" v-if="followUpMode === 'phone'">
          <div class="section-title">
            <el-icon :size="13" color="#F97316"><PhoneFilled /></el-icon> 电话随访
          </div>
          <div class="call-panel-wrapper">
            <CallPanel
              :patient-phone="patientCtx.patient.phone || ''"
              :operator-email="operatorEmail"
              @call-started="onCallStarted"
              @call-ended="onCallEnded"
              @error="(msg: string) => ElMessage.warning(msg)"
            />
          </div>
        </div>

        <!-- 语音录音 & 音频上传 -->
        <div class="section-block" v-if="followUpMode === 'phone' || followUpMode === 'onsite'">
          <div class="section-title">
            <el-icon :size="13" color="#e6a23c"><Microphone /></el-icon>
            {{ followUpMode === 'onsite' ? '面对面录音' : '录音 / 音频' }}
          </div>
          <div class="call-panel-wrapper">
            <!-- 麦克风录音面板 -->
            <div class="mic-record-panel">
              <!-- 待机态 -->
              <div v-if="recorder.state.value === 'idle'" class="mic-idle" @click="startMicRecording">
                <el-icon :size="14" color="#F97316"><Microphone /></el-icon>
                <span class="mic-hint">开始录音对话</span>
              </div>

              <!-- 录音中 / 暂停 -->
              <div v-else-if="recorder.state.value === 'recording' || recorder.state.value === 'paused'" class="mic-active">
                <div class="mic-status-row">
                  <span class="mic-pulse" :class="{ paused: recorder.state.value === 'paused' }"></span>
                  <span class="mic-status-text">
                    {{ recorder.state.value === 'paused' ? '已暂停' : '录音中' }}
                  </span>
                  <span class="mic-duration">{{ recorder.formatDuration(recorder.duration.value) }}</span>
                  <div class="mic-volume-bar">
                    <div class="mic-volume-fill" :style="{ width: recorder.volumeLevel.value + '%' }"></div>
                  </div>
                </div>
                <div class="mic-controls">
                  <el-button
                    v-if="recorder.state.value === 'recording'"
                    size="small" @click="recorder.pause()" :icon="VideoPause" type="warning" plain
                  >暂停</el-button>
                  <el-button
                    v-else
                    size="small" type="success" @click="recorder.resume()" :icon="VideoPlay"
                  >继续</el-button>
                  <el-button size="small" type="danger" @click="stopMicRecording" :icon="CircleClose">
                    停止
                  </el-button>
                </div>
                <!-- 实时转写区域 -->
                <div class="mic-transcript-live" v-if="transcriptLines.length || recorder.currentSentence.value">
                  <div class="mic-transcript-header">
                    <span class="mic-transcript-label">实时转写</span>
                    <span class="mic-transcript-count">{{ transcriptLines.length }} 句</span>
                  </div>
                  <div ref="transcriptScrollRef" class="mic-transcript-scroll">
                    <TransitionGroup name="asr-line" tag="div">
                      <div v-for="(line, idx) in transcriptLines" :key="'l' + idx" class="asr-line-item">
                        <span class="asr-line-idx">{{ idx + 1 }}</span>
                        <span class="asr-line-text">{{ line }}</span>
                      </div>
                    </TransitionGroup>
                    <div v-if="recorder.currentSentence.value" class="asr-line-item asr-line-current">
                      <span class="asr-line-idx">{{ transcriptLines.length + 1 }}</span>
                      <span class="asr-line-text">{{ recorder.currentSentence.value }}<span class="asr-cursor">|</span></span>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 录制完成 -->
              <div v-else-if="recorder.state.value === 'stopped'" class="mic-done">
                <div v-if="recorder.extracting.value" class="mic-extracting">
                  <el-icon class="is-loading" :size="14" color="#F97316"><Loading /></el-icon>
                  <span>AI 正在提取数据...</span>
                </div>
                <template v-else>
                  <div class="mic-done-row">
                    <audio v-if="recorder.audioUrl.value" :src="recorder.audioUrl.value" controls style="height:28px; flex:1;" />
                    <span class="mic-duration-final">{{ recorder.formatDuration(recorder.duration.value) }}</span>
                  </div>
                  <div v-if="recorder.extractedData.value" class="mic-extract-ok">
                    <el-icon :size="12" color="#67c23a"><CircleCheck /></el-icon>
                    <span>数据已提取并填入表单</span>
                  </div>
                  <div v-if="recorder.error.value" class="mic-extract-err">
                    <el-icon :size="12" color="#f56c6c"><WarningFilled /></el-icon>
                    <span>{{ recorder.error.value }}</span>
                  </div>
                  <el-button size="small" type="primary" plain @click="recorder.reset()">重新录音</el-button>
                </template>
              </div>
            </div>

            <!-- 音频上传 -->
            <div
              class="audio-upload-zone"
              :class="{ 'drag-over': audioDragOver }"
              @dragover.prevent="audioDragOver = true"
              @dragleave="audioDragOver = false"
              @drop.prevent="onAudioDrop"
              @click="triggerAudioInput"
            >
              <input ref="audioInputRef" type="file"
                accept=".wav,.mp3,.m4a,.flac,.ogg,.amr,.wma"
                style="display:none" @change="onAudioFileSelected" />
              <template v-if="audioUploading">
                <el-icon class="is-loading" :size="14" color="#F97316"><Loading /></el-icon>
                <span class="upload-hint">上传中...</span>
              </template>
              <template v-else>
                <el-icon :size="14" color="#909399"><Headset /></el-icon>
                <span class="upload-hint">拖入或点击上传音频</span>
              </template>
            </div>
          </div>

          <!-- 处理进度 -->
          <div v-if="voice.voiceStep.value === 'processing'" class="voice-progress">
            <el-steps :active="voice.processingStep.value" direction="horizontal" :space="100" simple>
              <el-step title="录音" />
              <el-step title="识别" />
              <el-step title="提取" />
            </el-steps>
            <div class="progress-hint">{{ voice.processingHint.value }}</div>
          </div>

          <!-- 转写文本 -->
          <div v-if="voice.voiceStep.value === 'done' || voice.voiceStep.value === 'extracted'" class="transcript-box">
            <div class="section-title"><el-icon :size="13"><Document /></el-icon> 对话转写</div>
            <el-input v-model="voice.voiceTranscript.value" type="textarea" :rows="3" resize="vertical" />
            <el-button type="primary" plain size="small" style="margin-top:4px;"
              @click="voice.doReExtract()" :loading="voice.reExtractLoading.value">重新提取</el-button>
          </div>

          <!-- 失败 -->
          <div v-if="voice.voiceStep.value === 'failed'" class="voice-failed">
            <el-result icon="warning" title="处理失败" :sub-title="voice.voiceErrorMsg.value">
              <template #extra>
                <el-button type="primary" size="small" @click="voice.retryProcessing()">重试</el-button>
              </template>
            </el-result>
          </div>
        </div>

        <!-- 最近通话记录 -->
        <div class="section-block" v-if="patientCtx.recentCalls?.length">
          <div class="section-title">
            <el-icon :size="13" color="#909399"><Phone /></el-icon> 通话记录
            <el-tag size="small" effect="plain" class="tag-mini" style="margin-left:4px">{{ patientCtx.recentCalls.length }}</el-tag>
          </div>
          <div class="call-list">
            <div v-for="call in patientCtx.recentCalls" :key="call.id" class="call-item-wrap">
              <div class="call-item">
                <span class="call-time">{{ call.callTime }}</span>
                <el-tag :type="call.status === '已接通' ? 'success' : 'danger'" size="small" class="tag-mini" effect="dark">
                  {{ call.status }}
                </el-tag>
                <span class="call-dur" v-if="call.duration">{{ formatDuration(call.duration) }}</span>
                <span class="call-operator" v-if="call.operatorName">{{ call.operatorName }}</span>
                <el-button
                  v-if="call.voiceSessionId && call.hasRecording"
                  :icon="PlayIcon"
                  size="small"
                  circle
                  type="success"
                  plain
                  title="播放录音"
                  @click="toggleCallAudio(call)"
                />
              </div>
              <div v-if="playingCallId === call.id" class="call-audio-player">
                <audio :src="getCallAudioUrl(call.voiceSessionId)" controls autoplay
                  style="width:100%; height:28px;" @ended="playingCallId = null" />
              </div>
            </div>
          </div>
        </div>

        <!-- 活跃计划 -->
        <div class="section-block" v-if="patientCtx.activePlans?.length">
          <div class="section-title">
            <el-icon :size="13" color="#F97316"><DataLine /></el-icon> 随访计划
          </div>
          <div v-for="plan in patientCtx.activePlans" :key="plan.id" class="plan-mini">
            <div class="plan-info">
              <span class="plan-mini-name">{{ plan.planName }}</span>
              <div class="plan-detail-row">
                <el-tag size="small" type="info" effect="plain" class="tag-mini">{{ frequencyLabel(plan.frequency) }}</el-tag>
                <span v-if="plan.nextFollowDate" class="plan-next">下次: {{ plan.nextFollowDate }}</span>
              </div>
            </div>
            <el-progress
              :percentage="plan.totalVisits ? Math.round(plan.completedVisits / plan.totalVisits * 100) : 0"
              :stroke-width="6"
              :color="planProgressColor(plan)"
              style="width:80px;"
            />
            <span class="plan-mini-text">{{ plan.completedVisits }}/{{ plan.totalVisits }}</span>
          </div>
        </div>

        <!-- 过敏 & 紧急联系人 -->
        <div class="section-block" v-if="patientCtx.profile?.allergyHistory || patientCtx.profile?.emergencyContact">
          <div class="section-title">
            <el-icon :size="13" color="#f56c6c"><Warning /></el-icon> 注意事项
          </div>
          <div class="notice-grid">
            <div v-if="patientCtx.profile.allergyHistory" class="notice-item notice-allergy">
              <span class="notice-label">过敏史</span>
              <span class="notice-val">{{ patientCtx.profile.allergyHistory }}</span>
            </div>
            <div v-if="patientCtx.profile.emergencyContact" class="notice-item">
              <span class="notice-label">紧急联系</span>
              <span class="notice-val">{{ patientCtx.profile.emergencyContact }} {{ patientCtx.profile.emergencyPhone }}</span>
            </div>
          </div>
        </div>
      </template>

      <el-empty v-else description="请从左侧选择一个随访任务" :image-size="80" />
    </div>

    <!-- ===== 右栏：随访表单 ===== -->
    <div class="panel panel-right">
      <template v-if="selectedTask">
        <div class="panel-header">
          <span class="panel-title">随访表单</span>
          <el-tag v-if="selectedTask.status === '已完成'" type="success" size="small" effect="dark">已完成</el-tag>
        </div>

        <!-- 随访方式选择 -->
        <div class="mode-selector">
          <el-radio-group v-model="followUpMode" size="small">
            <el-radio-button value="phone">
              <el-icon><Phone /></el-icon> 电话
            </el-radio-button>
            <el-radio-button value="onsite">
              <el-icon><Location /></el-icon> 上门
            </el-radio-button>
            <el-radio-button value="online">
              <el-icon><Monitor /></el-icon> 在线
            </el-radio-button>
          </el-radio-group>
        </div>

        <!-- 随访记录表单 -->
        <div class="form-scroll">
          <el-form label-position="top" size="small" class="compact-form">
            <div class="form-section-title"><el-icon><Odometer /></el-icon> 生命体征</div>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="收缩压(mmHg)" :class="{ 'field-flash': flashFields.has('vital_signs.blood_pressure') }">
                  <el-input-number v-model="form.systolic" :min="60" :max="250" controls-position="right" style="width:100%;" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="舒张压(mmHg)" :class="{ 'field-flash': flashFields.has('vital_signs.blood_pressure') }">
                  <el-input-number v-model="form.diastolic" :min="40" :max="150" controls-position="right" style="width:100%;" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="12">
              <el-col :span="8">
                <el-form-item label="血糖" :class="{ 'field-flash': flashFields.has('vital_signs.glucose') }">
                  <el-input-number v-model="form.glucose" :min="1" :max="30" :precision="1" :step="0.1" controls-position="right" style="width:100%;" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="体重(kg)" :class="{ 'field-flash': flashFields.has('vital_signs.weight') }">
                  <el-input-number v-model="form.weight" :min="20" :max="200" :precision="1" :step="0.5" controls-position="right" style="width:100%;" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="心率" :class="{ 'field-flash': flashFields.has('vital_signs.heart_rate') }">
                  <el-input-number v-model="form.heartRate" :min="30" :max="200" controls-position="right" style="width:100%;" />
                </el-form-item>
              </el-col>
            </el-row>

            <div class="form-section-title"><el-icon><Warning /></el-icon> 症状</div>
            <el-form-item :class="{ 'field-flash': flashFields.has('symptoms') }">
              <el-checkbox-group v-model="form.symptoms" class="symptom-group">
                <el-checkbox v-for="s in symptomOptions" :key="s" :label="s">{{ s }}</el-checkbox>
              </el-checkbox-group>
            </el-form-item>
            <el-form-item label="其他症状">
              <el-input v-model="form.otherSymptoms" placeholder="补充其他症状" />
            </el-form-item>

            <div class="form-section-title"><el-icon><Sunny /></el-icon> 生活方式</div>
            <el-row :gutter="12">
              <el-col :span="8">
                <el-form-item label="吸烟">
                  <el-select v-model="form.smoking" style="width:100%">
                    <el-option label="不吸" value="no" />
                    <el-option label="偶尔" value="occasional" />
                    <el-option label="经常" value="yes" />
                    <el-option label="已戒" value="quit" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="饮酒">
                  <el-select v-model="form.drinking" style="width:100%">
                    <el-option label="不饮" value="no" />
                    <el-option label="偶尔" value="occasional" />
                    <el-option label="经常" value="yes" />
                    <el-option label="已戒" value="quit" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="运动">
                  <el-select v-model="form.exercise" style="width:100%">
                    <el-option label="无" value="none" />
                    <el-option label="偶尔" value="low" />
                    <el-option label="规律" value="moderate" />
                    <el-option label="频繁" value="high" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="饮食依从">
                  <el-rate v-model="form.dietScore" :max="5" :texts="['很差','差','一般','好','很好']" show-text />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="睡眠质量">
                  <el-rate v-model="form.sleepScore" :max="5" :texts="['很差','差','一般','好','很好']" show-text />
                </el-form-item>
              </el-col>
            </el-row>

            <div class="form-section-title"><el-icon><Memo /></el-icon> 用药评估</div>
            <el-form-item label="用药依从" :class="{ 'field-flash': flashFields.has('medication_review.adherence') }">
              <el-radio-group v-model="form.medAdherence">
                <el-radio-button value="good">好</el-radio-button>
                <el-radio-button value="fair">一般</el-radio-button>
                <el-radio-button value="poor">差</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="副作用" :class="{ 'field-flash': flashFields.has('medication_review.side_effects') }">
                  <el-input v-model="form.sideEffects" placeholder="不良反应" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="用药调整">
                  <el-input v-model="form.medAdjustment" placeholder="用药变更" />
                </el-form-item>
              </el-col>
            </el-row>

            <div class="form-section-title"><el-icon><DataAnalysis /></el-icon> 评估</div>
            <el-form-item label="病情评估" :class="{ 'field-flash': flashFields.has('assessment') }">
              <el-radio-group v-model="form.assessment" class="assessment-group">
                <el-radio-button value="improved">
                  <span style="color:#67c23a">&#9650; 好转</span>
                </el-radio-button>
                <el-radio-button value="stable">
                  <span style="color:#F97316">&#9644; 稳定</span>
                </el-radio-button>
                <el-radio-button value="worsened">
                  <span style="color:#e6a23c">&#9660; 恶化</span>
                </el-radio-button>
                <el-radio-button value="critical">
                  <span style="color:#f56c6c">&#9888; 危急</span>
                </el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="转诊建议">
                  <el-select v-model="form.referral" style="width:100%">
                    <el-option label="无需" value="none" />
                    <el-option label="专科" value="specialist" />
                    <el-option label="住院" value="hospital" />
                    <el-option label="急诊" value="emergency" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="下次随访">
                  <el-date-picker v-model="form.nextFollowDate" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width:100%" />
                </el-form-item>
              </el-col>
            </el-row>
            <el-form-item label="备注">
              <el-input v-model="form.notes" type="textarea" :rows="2" placeholder="补充信息" />
            </el-form-item>
          </el-form>
        </div>

        <!-- 底部操作 -->
        <div class="form-footer">
          <el-button @click="resetForm" size="small" :icon="RefreshRight">重置</el-button>
          <el-button type="warning" size="small" plain @click="handleSaveDraft">暂存</el-button>
          <el-button type="primary" size="default" @click="handleComplete" :loading="submitting" :icon="CircleCheck">
            保存并完成
          </el-button>
        </div>
      </template>

      <el-empty v-else description="选择任务后填写随访表单" :image-size="80" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Search, Phone, FirstAidKit, Location, Monitor,
  Loading, Headset, Microphone, VideoPause, VideoPlay,
  User, Calendar, Wallet, MagicStick, Check, InfoFilled,
  TrendCharts, Memo, Document, Odometer, Coin, Warning,
  Tickets, ArrowDown, DataLine, Sunny, DataAnalysis,
  CircleCheck, CircleClose, WarningFilled, RefreshRight,
  PhoneFilled, Right,
} from '@element-plus/icons-vue'
import { followUpWorkstationAPI, voiceCallAPI } from '@/api'
import { VideoPlay as PlayIcon } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { useVoiceCall } from '@/composables/useVoiceCall'
import { useAudioRecorder } from '@/composables/useAudioRecorder'
import { useRouteAutoFilter } from '@/composables/useRouteAutoFilter'
import CallPanel from '@/components/CallPanel.vue'

const authStore = useAuthStore()
const voice = useVoiceCall()
const recorder = useAudioRecorder()

// ==================== 任务列表 ====================

interface Task {
  id: number
  patientName: string
  patientId: number
  disease: string
  phone: string
  gender: string
  age: number | null
  scheduledTime: string
  priority: string
  status: string
  type: string
  encounterType: string
  riskLevel: string
  scheduledDate: string
  planId: number | null
  notes: string
}

const taskList = ref<Task[]>([])
const keyword = ref('')
const statusFilter = ref('')
const sourceFilter = ref('')

const { applied: autoFilterApplied } = useRouteAutoFilter({
  keyword: (v) => { keyword.value = v },
  status: (v) => { statusFilter.value = v },
}, {
  onApplied: () => loadTasks(),
})
const dateRange = ref<[string, string] | null>(null)

const dateShortcuts = [
  { text: '今天', value: () => { const d = new Date(); return [d, d] } },
  { text: '近7天', value: () => { const e = new Date(); const s = new Date(); s.setDate(s.getDate() - 6); return [s, e] } },
  { text: '近30天', value: () => { const e = new Date(); const s = new Date(); s.setDate(s.getDate() - 29); return [s, e] } },
  { text: '本月', value: () => { const e = new Date(); const s = new Date(e.getFullYear(), e.getMonth(), 1); return [s, e] } },
]

const sourceOptions = [
  { label: '全部', value: '' },
  { label: '门诊', value: 'outpatient' },
  { label: '住院', value: 'inpatient' },
  { label: '体检', value: 'exam' },
]

const loadTasks = async () => {
  try {
    const params: any = {}
    if (statusFilter.value) params.status = statusFilter.value
    if (keyword.value) params.keyword = keyword.value
    if (sourceFilter.value) params.encounter_type = sourceFilter.value
    if (dateRange.value && dateRange.value[0]) params.date_start = dateRange.value[0]
    if (dateRange.value && dateRange.value[1]) params.date_end = dateRange.value[1]
    const res: any = await followUpWorkstationAPI.tasks(params)
    taskList.value = (res.data || []).map((t: any) => ({
      id: t.id,
      patientName: t.patientName,
      patientId: t.patientId,
      disease: t.disease || '',
      phone: t.phone || '',
      gender: t.gender || '',
      age: t.age,
      scheduledDate: t.scheduledDate || '',
      scheduledTime: t.scheduledTime || '',
      priority: t.priority,
      status: t.status,
      type: t.type || '',
      encounterType: t.encounterType || t.patientSource || '',
      riskLevel: t.riskLevel || '',
      planId: t.planId,
      notes: t.notes || '',
    }))
  } catch { /* ignore */ }
}

const pendingCount = computed(() => taskList.value.filter(t => t.status === '待处理').length)

// ==================== 选中任务 + 患者上下文 ====================

const selectedTask = ref<Task | null>(null)
const patientCtx = ref<any>(null)
const ctxLoading = ref(false)
const showHistory = ref(false)

const selectTask = async (task: Task) => {
  selectedTask.value = task
  // 同步患者ID到全局状态，确保AI助手使用正确的patient_id
  authStore.selectPatient({
    id: task.patientId,
    name: task.patientName,
    gender: task.gender || null,
    age: task.age || null,
    phone: task.phone || null,
  })
  resetForm()
  voice.reset()
  recorder.reset()
  showHistory.value = false

  ctxLoading.value = true
  try {
    const res: any = await followUpWorkstationAPI.patientContext(task.patientId)
    patientCtx.value = res.data
  } catch {
    patientCtx.value = null
  } finally {
    ctxLoading.value = false
  }
}

// ==================== 随访助手进度条 ====================

const activeGuideStep = ref<number | null>(null)
const toggleGuideStep = (i: number) => {
  activeGuideStep.value = activeGuideStep.value === i ? null : i
}

// 切换患者时关闭展开的步骤
watch(selectedTask, () => { activeGuideStep.value = null })

const guideSteps = [
  { name: '确认身份', fields: [] },
  { name: '生命体征', fields: ['systolic', 'diastolic', 'glucose'] },
  { name: '症状评估', fields: ['symptoms'] },
  { name: '生活方式', fields: ['smoking', 'exercise'] },
  { name: '用药情况', fields: ['medAdherence'] },
  { name: '综合评估', fields: ['assessment'] },
]

// 每步是否有数据
const stepCompleted = computed(() => {
  const s0 = !!selectedTask.value  // 确认身份
  const s1 = !!(form.systolic || form.diastolic || form.glucose || form.weight || form.heartRate) // 生命体征
  const s2 = form.symptoms.length > 0  // 症状
  const s3 = !!((form.smoking !== 'no') || (form.exercise !== 'moderate') || (form.dietScore !== 3) || (form.sleepScore !== 3) || (form.drinking !== 'no'))  // 生活方式（有任何改动）
  const s4 = !!((form.medAdherence !== 'good') || form.sideEffects || form.medAdjustment)  // 用药
  const s5 = !!((form.assessment !== 'stable') || form.notes || form.referral !== 'none')  // 评估
  return [s0, s1, s2, s3, s4, s5]
})

// 当前应聚焦的步骤（第一个未完成的）
const currentGuideStep = computed(() => {
  const idx = stepCompleted.value.indexOf(false)
  return idx === -1 ? guideSteps.length : idx
})

// 已完成步骤数
const completedStepCount = computed(() => stepCompleted.value.filter(Boolean).length)

const guideProgress = computed(() => Math.round((completedStepCount.value / guideSteps.length) * 100))

const guideStepLabel = computed(() => {
  if (completedStepCount.value >= guideSteps.length) return '全部完成'
  return `${completedStepCount.value}/${guideSteps.length}`
})

const guideHintTexts = [
  '请先向患者确认身份信息',
  '询问并记录血压、血糖等生命体征',
  '询问近期是否有头晕、胸闷等不适症状',
  '了解患者的吸烟、运动、饮食情况',
  '确认患者是否按时服药、有无副作用',
  '根据以上信息做出综合评估并填写备注',
]

const guideHintText = computed(() => {
  if (completedStepCount.value >= guideSteps.length) return '所有信息已采集完毕，请核对后提交'
  return guideHintTexts[currentGuideStep.value] || guideHintTexts[guideHintTexts.length - 1]
})

// ==================== 实时增量提取（录音中每5s自动提取） ====================

const realtimeExtracting = ref(false)
const flashFields = reactive(new Set<string>())
const recentlyChangedSteps = reactive(new Set<number>())
const realtimeNotifications = ref<{ id: number; text: string; type: string }[]>([])
let _lastExtractedTranscript = ''  // 上次提取时的转写文本
let _lastExtractedData: any = null // 上次提取的结果
let _extractTimer: ReturnType<typeof setTimeout> | null = null
let _extractCallCount = 0
let _notifyId = 0

// 监听录音状态：开始录音时启动提取定时器，停止时清除
watch(() => recorder.state.value, (newState, oldState) => {
  if (newState === 'recording' && oldState !== 'paused') {
    // 全新开始录音
    _extractCallCount = 0
    _lastExtractedTranscript = ''
    _lastExtractedData = null
    realtimeNotifications.value = []
    // 首次等 10 秒
    _scheduleExtract(10000)
  } else if (newState === 'recording' && oldState === 'paused') {
    // 从暂停恢复
    _scheduleExtract(5000)
  } else if (newState === 'paused' || newState === 'stopped' || newState === 'idle') {
    _clearExtractTimer()
  }
})

function _scheduleExtract(delayMs: number) {
  _clearExtractTimer()
  _extractTimer = setTimeout(() => _doRealtimeExtract(), delayMs)
}

function _clearExtractTimer() {
  if (_extractTimer) {
    clearTimeout(_extractTimer)
    _extractTimer = null
  }
}

async function _doRealtimeExtract() {
  if (recorder.state.value !== 'recording') return

  const currentText = (recorder.finalTranscript.value || '').trim()
  // 没有新内容或内容太短，跳过
  if (!currentText || currentText.length < 10 || currentText === _lastExtractedTranscript) {
    _scheduleExtract(5000)
    return
  }

  realtimeExtracting.value = true
  _extractCallCount++

  try {
    const res: any = await voiceCallAPI.extractIncremental({
      transcript: currentText,
      previous_data: _lastExtractedData || undefined,
    })

    if (res.data && recorder.state.value === 'recording') {
      const extracted = res.data
      const changedFields: string[] = res.changed_fields || []

      if (extracted) {
        // 应用到表单
        applyExtractedData(extracted)
        _lastExtractedData = extracted
        _lastExtractedTranscript = currentText

        // 触发高亮闪烁
        if (changedFields.length > 0) {
          _flashChangedFields(changedFields)
          _showDetectNotifications(changedFields)
          _highlightGuideSteps(changedFields)
        }
      }
    }
  } catch (e) {
    console.warn('实时提取失败:', e)
  } finally {
    realtimeExtracting.value = false
  }

  // 继续下一轮（5秒）
  if (recorder.state.value === 'recording') {
    _scheduleExtract(5000)
  }
}

/** 触发表单字段闪烁高亮 */
function _flashChangedFields(fields: string[]) {
  fields.forEach(f => flashFields.add(f))
  setTimeout(() => {
    fields.forEach(f => flashFields.delete(f))
  }, 3000)
}

/** 高亮进度条对应步骤 */
function _highlightGuideSteps(fields: string[]) {
  const stepMap: Record<string, number> = {
    'vital_signs.blood_pressure': 1, 'vital_signs.glucose': 1, 'vital_signs.weight': 1, 'vital_signs.heart_rate': 1,
    'symptoms': 2,
    'lifestyle.smoking': 3, 'lifestyle.exercise_freq': 3, 'lifestyle.diet_compliance': 3,
    'medication_review.adherence': 4, 'medication_review.side_effects': 4,
    'assessment': 5,
  }
  const steps = new Set<number>()
  fields.forEach(f => { if (stepMap[f] !== undefined) steps.add(stepMap[f]) })
  steps.forEach(s => recentlyChangedSteps.add(s))
  setTimeout(() => {
    steps.forEach(s => recentlyChangedSteps.delete(s))
  }, 4000)
}

/** 显示实时检测通知徽章 */
function _showDetectNotifications(fields: string[]) {
  const labelMap: Record<string, [string, string]> = {
    'vital_signs.blood_pressure': ['检测到血压', 'bp'],
    'vital_signs.glucose': ['检测到血糖', 'glucose'],
    'vital_signs.weight': ['检测到体重', 'weight'],
    'vital_signs.heart_rate': ['检测到心率', 'hr'],
    'symptoms': ['检测到症状', 'symptom'],
    'lifestyle.smoking': ['检测到吸烟情况', 'lifestyle'],
    'lifestyle.exercise_freq': ['检测到运动情况', 'lifestyle'],
    'lifestyle.diet_compliance': ['检测到饮食情况', 'lifestyle'],
    'medication_review.adherence': ['检测到用药情况', 'med'],
    'medication_review.side_effects': ['检测到副作用', 'med'],
    'assessment': ['检测到病情评估', 'assess'],
  }

  const newNotifs: typeof realtimeNotifications.value = []
  // 去重同类型
  const seenTypes = new Set<string>()
  fields.forEach(f => {
    const [text, type] = labelMap[f] || [f, 'default']
    if (!seenTypes.has(type)) {
      seenTypes.add(type)
      newNotifs.push({ id: ++_notifyId, text, type })
    }
  })

  realtimeNotifications.value = [...realtimeNotifications.value, ...newNotifs].slice(-5)
  // 4秒后移除这批
  const ids = newNotifs.map(n => n.id)
  setTimeout(() => {
    realtimeNotifications.value = realtimeNotifications.value.filter(n => !ids.includes(n.id))
  }, 4000)
}

// 清理
onBeforeUnmount(() => {
  _clearExtractTimer()
})

// ==================== 随访模式 ====================

const followUpMode = ref<'phone' | 'onsite' | 'online'>('phone')

watch(selectedTask, (task) => {
  if (!task) return
  const typeMap: Record<string, 'phone' | 'onsite' | 'online'> = {
    '电话随访': 'phone', '上门随访': 'onsite', '在线随访': 'online',
  }
  followUpMode.value = typeMap[task.type] || 'phone'
})

// ==================== 通话 ====================

const operatorEmail = computed(() => authStore.userInfo?.email || authStore.userInfo?.username || '')

const onCallStarted = () => { /* 通话已开始 */ }

const onCallEnded = async (sessionId: string, duration: number) => {
  if (!selectedTask.value) return
  await voice.handleCallFinished({
    tcccSessionId: sessionId,
    patientId: selectedTask.value.patientId,
    planId: selectedTask.value.planId || undefined,
    taskItemId: selectedTask.value.id,
    duration,
    operatorName: authStore.userInfo?.name || '',
    phone: patientCtx.value?.patient?.phone || '',
  })
}

// AI 提取完成后预填表单
watch(() => voice.extractedData.value, (data) => {
  if (!data) return
  applyExtractedData(data)
})

watch(() => recorder.extractedData.value, (data) => {
  if (!data) return
  applyExtractedData(data)
  voice.voiceSessionId.value = recorder.sessionId.value
  voice.callLogId.value = recorder.callLogId.value
})

function applyExtractedData(data: any) {
  if (data.vital_signs) {
    if (data.vital_signs.blood_pressure) {
      const parts = String(data.vital_signs.blood_pressure).split('/')
      if (parts.length === 2) {
        form.systolic = parseInt(parts[0]) || undefined
        form.diastolic = parseInt(parts[1]) || undefined
      }
    }
    if (data.vital_signs.glucose) form.glucose = parseFloat(data.vital_signs.glucose) || undefined
    if (data.vital_signs.weight) form.weight = parseFloat(data.vital_signs.weight) || undefined
    if (data.vital_signs.heart_rate) form.heartRate = parseInt(data.vital_signs.heart_rate) || undefined
  }
  if (Array.isArray(data.symptoms)) form.symptoms = data.symptoms
  if (data.lifestyle) {
    form.smoking = data.lifestyle.smoking || 'no'
    form.exercise = data.lifestyle.exercise_freq || 'moderate'
    form.diet = data.lifestyle.diet_compliance || 'good'
  }
  if (data.medication_review) {
    form.medAdherence = data.medication_review.adherence || 'good'
    form.sideEffects = data.medication_review.side_effects || ''
  }
  if (data.assessment) form.assessment = data.assessment
  if (data.notes) form.notes = data.notes
}

// ==================== 实时转写 ====================

const transcriptScrollRef = ref<HTMLElement | null>(null)

const transcriptLines = computed(() => {
  const text = recorder.finalTranscript.value || ''
  return text.split('\n').filter((l: string) => l.trim())
})

watch(
  [() => recorder.finalTranscript.value, () => recorder.currentSentence.value],
  () => {
    nextTick(() => {
      const el = transcriptScrollRef.value
      if (el) el.scrollTop = el.scrollHeight
    })
  },
)

// ==================== 麦克风录音 ====================

const startMicRecording = async () => {
  if (!selectedTask.value) return
  const ok = await recorder.start(
    selectedTask.value.patientId,
    selectedTask.value.planId || undefined,
    authStore.userInfo?.name || '',
  )
  if (!ok) {
    ElMessage.warning(recorder.error.value || '录音启动失败')
  }
}

const stopMicRecording = async () => {
  await recorder.stop()
  if (recorder.extractedData.value) {
    ElMessage.success('AI 数据提取完成，请核对后保存')
  } else if (recorder.error.value) {
    ElMessage.warning(recorder.error.value)
  }
}

// ==================== 音频上传 ====================

const audioDragOver = ref(false)
const audioUploading = ref(false)
const audioInputRef = ref<HTMLInputElement>()

const triggerAudioInput = () => audioInputRef.value?.click()

const onAudioDrop = (e: DragEvent) => {
  audioDragOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) handleAudioUpload(file)
}

const onAudioFileSelected = (e: Event) => {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) handleAudioUpload(file)
  if (audioInputRef.value) audioInputRef.value.value = ''
}

const handleAudioUpload = async (file: File) => {
  if (!selectedTask.value) return
  const allowed = ['.wav', '.mp3', '.m4a', '.flac', '.ogg', '.amr', '.wma']
  const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase()
  if (!allowed.includes(ext)) {
    ElMessage.warning(`不支持的格式，请上传: ${allowed.join(', ')}`)
    return
  }
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.warning('文件过大，最大 50MB')
    return
  }

  audioUploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('patient_id', String(selectedTask.value.patientId))
    if (selectedTask.value.planId) formData.append('plan_id', String(selectedTask.value.planId))
    formData.append('operator_name', authStore.userInfo?.name || '')

    const res: any = await voiceCallAPI.uploadAudio(formData)
    ElMessage.success('音频已上传，正在识别...')
    voice.startProcessing(res.data?.session_id, res.data?.call_log_id)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '上传失败')
  } finally {
    audioUploading.value = false
  }
}

// ==================== 通话录音播放 ====================

const playingCallId = ref<number | null>(null)

const toggleCallAudio = (call: any) => {
  playingCallId.value = playingCallId.value === call.id ? null : call.id
}

const getCallAudioUrl = (voiceSessionId: number) => {
  const token = authStore.token
  return `/api/voice-call/audio/${voiceSessionId}?token=${token}`
}

// ==================== 随访表单 ====================

const symptomOptions = ['头晕', '头痛', '胸闷', '心悸', '乏力', '口渴多饮', '视物模糊', '肢体麻木', '恶心', '水肿']

const form = reactive({
  systolic: undefined as number | undefined,
  diastolic: undefined as number | undefined,
  glucose: undefined as number | undefined,
  weight: undefined as number | undefined,
  heartRate: undefined as number | undefined,
  symptoms: [] as string[],
  otherSymptoms: '',
  smoking: 'no',
  drinking: 'no',
  exercise: 'moderate',
  diet: 'good',
  dietScore: 3,
  sleepScore: 3,
  medAdherence: 'good',
  sideEffects: '',
  medAdjustment: '',
  assessment: 'stable',
  referral: 'none',
  nextFollowDate: '',
  notes: '',
})

function resetForm() {
  form.systolic = undefined
  form.diastolic = undefined
  form.glucose = undefined
  form.weight = undefined
  form.heartRate = undefined
  form.symptoms = []
  form.otherSymptoms = ''
  form.smoking = 'no'
  form.drinking = 'no'
  form.exercise = 'moderate'
  form.diet = 'good'
  form.dietScore = 3
  form.sleepScore = 3
  form.medAdherence = 'good'
  form.sideEffects = ''
  form.medAdjustment = ''
  form.assessment = 'stable'
  form.referral = 'none'
  form.nextFollowDate = ''
  form.notes = ''
}

// ==================== 暂存草稿 ====================

const handleSaveDraft = () => {
  ElMessage.success('已暂存草稿')
}

// ==================== 提交完成 ====================

const submitting = ref(false)

const handleComplete = async () => {
  if (!selectedTask.value) return
  submitting.value = true
  try {
    const bp = (form.systolic && form.diastolic)
      ? `${form.systolic}/${form.diastolic}` : undefined

    await followUpWorkstationAPI.complete({
      task_item_id: selectedTask.value.id,
      visit_type: followUpMode.value === 'phone' ? 'phone'
        : followUpMode.value === 'onsite' ? 'home' : 'online',
      visitor: authStore.userInfo?.name || '',
      vital_signs: {
        blood_pressure: bp,
        glucose: form.glucose ? String(form.glucose) : undefined,
        weight: form.weight ? String(form.weight) : undefined,
        heart_rate: form.heartRate ? String(form.heartRate) : undefined,
      },
      symptoms: { items: form.symptoms, other: form.otherSymptoms },
      lifestyle: {
        smoking: form.smoking,
        drinking: form.drinking,
        exercise_freq: form.exercise,
        diet_compliance: form.diet,
        diet_score: form.dietScore,
        sleep_score: form.sleepScore,
      },
      medication_review: {
        adherence: form.medAdherence,
        side_effects: form.sideEffects,
        adjustment: form.medAdjustment,
      },
      assessment: form.assessment,
      referral: form.referral,
      next_follow_date: form.nextFollowDate || undefined,
      notes: form.notes,
      call_log_id: voice.callLogId.value || undefined,
      voice_session_id: voice.voiceSessionId.value || undefined,
    })

    ElMessage.success(`${selectedTask.value.patientName} 的随访已完成`)
    selectedTask.value.status = '已完成'

    const nextTask = taskList.value.find(t => t.status === '待处理' && t.id !== selectedTask.value!.id)
    if (nextTask) {
      selectTask(nextTask)
    } else {
      selectedTask.value = null
      patientCtx.value = null
      resetForm()
      voice.reset()
    }

    loadTasks()
  } catch {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

// ==================== 辅助函数 ====================

const diseaseLabel = (t: string) => {
  const map: Record<string, string> = {
    diabetes: '糖尿病', hypertension: '高血压', both: '糖尿病+高血压',
    chd: '冠心病', copd: 'COPD',
  }
  return map[t] || t
}

const sourceLabel = (s: string) => ({
  outpatient: '门诊', inpatient: '住院', exam: '体检',
}[s] || s)

const sourceTagType = (s: string) => ({
  outpatient: 'primary', inpatient: 'success', exam: 'warning',
}[s] || 'info') as any

const riskTagType = (p: string) => {
  return ({ '高': 'danger', '中': 'warning', '低': 'success', 'high': 'danger', 'medium': 'warning', 'low': 'success' }[p] || 'info') as any
}

const riskLevelLabel = (r: string) => ({ high: '高', medium: '中', low: '低' }[r] || r)

const visitTypeLabel = (t: string) => {
  return ({ phone: '电话', home: '上门', onsite: '上门', online: '在线', scheduled: '门诊', clinic: '门诊' }[t] || t)
}

const assessmentLabel = (a: string) => {
  return ({ improved: '好转', stable: '稳定', worsened: '恶化', critical: '危急' }[a] || a || '未评估')
}

const assessmentTagType = (a: string) => {
  return ({ improved: 'success', stable: 'info', worsened: 'warning', critical: 'danger' }[a] || 'info') as any
}

const frequencyLabel = (f: string) => ({
  weekly: '每周', biweekly: '双周', monthly: '每月', quarterly: '每季',
}[f] || f)

const formatDuration = (sec: number) => {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

const glucoseClass = (val: number) => {
  if (val >= 11.1) return 'val-danger'
  if (val >= 7.0) return 'val-warning'
  if (val < 3.9) return 'val-danger'
  return 'val-normal'
}

const glucoseTypeLabel = (t: string) => ({
  fasting: '空腹', before_meal: '餐前', after_meal: '餐后', random: '随机', before_sleep: '睡前',
}[t] || t)

const bpClass = (sys: number) => {
  if (sys >= 180) return 'val-danger'
  if (sys >= 140) return 'val-warning'
  return 'val-normal'
}

const smokingLabel = (v: string) => ({ no: '不吸烟', occasional: '偶尔', yes: '经常', quit: '已戒' }[v] || v)
const drinkingLabel = (v: string) => ({ no: '不饮酒', occasional: '偶尔', yes: '经常', quit: '已戒' }[v] || v)
const exerciseLabel = (v: string) => ({ none: '无运动', low: '偶尔', moderate: '规律', high: '频繁' }[v] || v)
const medAdherenceLabel = (v: string) => ({ good: '好', fair: '一般', poor: '差' }[v] || v)
const referralLabel = (v: string) => ({ none: '无需转诊', specialist: '转专科', hospital: '转住院', emergency: '急诊' }[v] || v)

const planProgressColor = (plan: any) => {
  const pct = plan.totalVisits ? (plan.completedVisits / plan.totalVisits) : 0
  if (pct >= 0.8) return '#67c23a'
  if (pct >= 0.4) return '#F97316'
  return '#e6a23c'
}

// ==================== 初始化 ====================

onMounted(() => {
  if (!autoFilterApplied.value) loadTasks()
})
</script>

<style scoped>
.workstation {
  display: flex;
  gap: 8px;
  height: calc(100vh - 120px);
  overflow: hidden;
}

.panel {
  background: #fff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-left { width: 270px; flex-shrink: 0; }
.panel-center { flex: 1; overflow-y: auto; padding: 10px; }
.panel-right { width: 380px; flex-shrink: 0; }

.panel-header {
  padding: 8px 12px;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  gap: 6px;
}
.panel-title { font-size: 13px; font-weight: 600; color: #303133; }
.header-stat { font-size: 11px; color: #c0c4cc; margin-left: auto; }

.tag-mini { font-size: 11px !important; padding: 0 4px !important; height: 18px !important; line-height: 18px !important; }

/* ===== 左栏 ===== */
.filter-bar { padding: 6px 8px; border-bottom: 1px solid #f0f0f0; display: flex; flex-direction: column; gap: 4px; }
.task-scroll { flex: 1; overflow-y: auto; padding: 4px 6px; }

.task-item {
  padding: 6px 8px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  margin-bottom: 4px;
  cursor: pointer;
  transition: all 0.15s;
}
.task-item:hover { border-color: #F97316; background: #FFF7ED; }
.task-item.active { border-color: #F97316; background: #FFF7ED; }
.task-item.completed { opacity: 0.55; }

.task-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 2px; }
.task-row:last-child { margin-bottom: 0; }
.task-name-group { display: flex; align-items: center; gap: 4px; }
.patient-name { font-size: 13px; font-weight: 600; color: #303133; }
.task-meta { display: flex; gap: 6px; margin-bottom: 2px; flex-wrap: wrap; }
.meta-chip { display: inline-flex; align-items: center; gap: 2px; font-size: 11px; padding: 0 4px; border-radius: 3px; height: 16px; line-height: 16px; }
.meta-disease { background: #fdf6ec; color: #e6a23c; }
.meta-phone { background: #FFF7ED; color: #F97316; }
.task-time { font-size: 11px; color: #909399; }

/* ===== 中栏 ===== */
.patient-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: linear-gradient(135deg, #f0f7ff 0%, #f5f7fa 100%);
  border-radius: 6px;
  margin-bottom: 8px;
  border: 1px solid #e1ecf7;
}
.patient-avatar { background: linear-gradient(135deg, #F97316, #FB923C); flex-shrink: 0; font-size: 16px; }
.patient-card-body { flex: 1; min-width: 0; }
.patient-card-top { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; margin-bottom: 3px; }
.patient-card-name { font-size: 15px; font-weight: 700; color: #303133; }
.patient-age { font-size: 12px; color: #909399; }
.patient-card-bottom { display: flex; gap: 8px; flex-wrap: wrap; }
.patient-detail { display: flex; align-items: center; gap: 2px; font-size: 11px; color: #606266; }

.patient-stats-mini { display: flex; gap: 12px; flex-shrink: 0; }
.stat-num { display: flex; flex-direction: column; align-items: center; }
.stat-val { font-size: 18px; font-weight: 700; color: #F97316; line-height: 1; }
.stat-lbl { font-size: 10px; color: #909399; margin-top: 2px; }

/* 随访助手进度条 */
.guide-progress-bar {
  background: #fffbf0;
  border: 1px solid #faecd8;
  border-radius: 6px;
  padding: 8px 10px;
  margin-bottom: 8px;
}
.guide-header { display: flex; align-items: center; gap: 4px; margin-bottom: 6px; }
.guide-title { font-size: 12px; font-weight: 600; color: #303133; }
.guide-step-text { font-size: 11px; color: #909399; margin-left: auto; }

.guide-steps { display: flex; align-items: center; position: relative; margin-bottom: 6px; padding: 0 4px; }
.guide-step { display: flex; flex-direction: column; align-items: center; z-index: 1; flex: 1; }
.guide-dot {
  width: 18px; height: 18px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 10px; font-weight: 600; margin-bottom: 2px;
  transition: all 0.3s;
}
.guide-step.done .guide-dot { background: #67c23a; color: #fff; }
.guide-step.current .guide-dot { background: #F97316; color: #fff; box-shadow: 0 0 0 3px rgba(249,115,22,0.2); }
.guide-step.future .guide-dot { background: #ebeef5; color: #c0c4cc; }
.guide-step-name { font-size: 10px; color: #909399; white-space: nowrap; }
.guide-step.current .guide-step-name { color: #F97316; font-weight: 600; }
.guide-step.done .guide-step-name { color: #67c23a; }

.guide-line {
  position: absolute; top: 9px; left: 24px; right: 24px; height: 2px;
  background: #ebeef5; border-radius: 1px; z-index: 0;
}
.guide-line-fill { height: 100%; background: linear-gradient(90deg, #67c23a, #F97316); border-radius: 1px; transition: width 0.3s; }

.guide-hint {
  display: flex; align-items: center; gap: 4px;
  font-size: 11px; color: #e6a23c;
  background: #fff8e6; border-radius: 4px; padding: 4px 8px;
}
.guide-step { cursor: pointer; transition: transform 0.15s; }
.guide-step:hover { transform: translateY(-2px); }
.guide-step.selected .guide-dot { box-shadow: 0 0 0 3px rgba(249,115,22,0.35); }
.guide-step.selected .guide-step-name { color: #F97316; font-weight: 600; }

/* 步骤详情面板 */
.guide-detail-panel {
  background: #f8fafc; border: 1px solid #e4e7ed; border-radius: 6px;
  padding: 8px 10px; margin-top: 6px; font-size: 12px;
}
.gd-title { font-weight: 600; color: #303133; margin-bottom: 6px; font-size: 12px; }
.gd-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 12px; }
.gd-item { display: flex; align-items: center; gap: 4px; }
.gd-label { color: #909399; min-width: 48px; flex-shrink: 0; }
.gd-val { color: #303133; font-weight: 500; }
.gd-sub { margin-bottom: 6px; }
.gd-sub-title { font-size: 11px; font-weight: 600; color: #606266; margin-bottom: 3px; display: flex; align-items: center; gap: 4px; }
.gd-data-row { display: flex; align-items: center; gap: 8px; padding: 2px 0; }
.gd-time { color: #909399; font-size: 11px; min-width: 64px; }
.gd-extra { color: #909399; font-size: 11px; }
.gd-form-hint {
  display: flex; align-items: center; gap: 4px; margin-top: 6px;
  font-size: 11px; color: #F97316; background: #FFF7ED; border-radius: 4px; padding: 4px 8px;
}
.gd-med-item {
  display: flex; align-items: center; gap: 6px; padding: 3px 0;
  border-bottom: 1px dashed #ebeef5;
}
.gd-med-item:last-child { border-bottom: none; }
.gd-med-name { font-weight: 600; color: #303133; }
.gd-med-dosage { color: #e6a23c; font-size: 11px; }
.gd-med-freq { color: #909399; font-size: 11px; }
.gd-empty { color: #c0c4cc; font-size: 11px; font-style: italic; padding: 4px 0; }
.gd-notes { color: #606266; font-size: 11px; margin-top: 4px; padding: 4px 6px; background: #fafafa; border-radius: 3px; }

.guide-detail-enter-active, .guide-detail-leave-active { transition: all 0.2s ease; }
.guide-detail-enter-from, .guide-detail-leave-to { opacity: 0; max-height: 0; margin-top: 0; }
.guide-detail-enter-to, .guide-detail-leave-from { opacity: 1; max-height: 300px; margin-top: 6px; }

/* 健康数据 */
.section-block { margin-bottom: 8px; }
.section-title {
  font-size: 12px; font-weight: 600; color: #606266;
  margin-bottom: 4px; display: flex; align-items: center; gap: 4px;
}
.section-title.clickable { cursor: pointer; user-select: none; }
.section-title .rotate-180 { transform: rotate(180deg); transition: transform 0.2s; }

.health-data-grid { display: flex; gap: 8px; }
.health-col { flex: 1; background: #fafafa; border-radius: 4px; padding: 6px 8px; border: 1px solid #f0f0f0; }
.health-col-title { font-size: 11px; font-weight: 600; color: #606266; margin-bottom: 4px; display: flex; align-items: center; gap: 4px; }
.hd-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
.hd-row { display: flex; align-items: center; gap: 6px; padding: 1px 0; font-size: 12px; }
.hd-time { color: #909399; font-size: 11px; min-width: 52px; }
.hd-value { font-weight: 600; font-variant-numeric: tabular-nums; }
.hd-type { font-size: 10px; color: #c0c4cc; }
.hd-hr { font-size: 10px; color: #909399; }
.val-normal { color: #67c23a; }
.val-warning { color: #e6a23c; }
.val-danger { color: #f56c6c; }

/* 用药列表 */
.med-list { display: flex; flex-direction: column; gap: 2px; }
.med-item {
  display: flex; align-items: center; gap: 6px;
  padding: 4px 8px; background: #f0faf0; border-radius: 4px;
  font-size: 12px; border-left: 2px solid #67c23a;
}
.med-name { font-weight: 600; color: #303133; }
.med-dosage { color: #e6a23c; font-size: 11px; }
.med-freq { color: #909399; font-size: 11px; }

/* 上次随访 */
.last-followup {
  background: #fafafa; border-radius: 4px; padding: 6px 10px;
  border-left: 3px solid #F97316;
}
.lf-row { display: flex; align-items: center; gap: 6px; margin-bottom: 3px; flex-wrap: wrap; }
.lf-date { font-size: 12px; font-weight: 600; color: #303133; }
.lf-visitor { font-size: 11px; color: #909399; display: flex; align-items: center; gap: 2px; }
.lf-vitals { display: flex; gap: 6px; margin-bottom: 2px; flex-wrap: wrap; }
.vital-chip {
  display: inline-flex; align-items: center; gap: 2px;
  font-size: 11px; padding: 1px 6px; border-radius: 3px;
}
.vital-bp { background: #fef0f0; color: #f56c6c; }
.vital-glucose { background: #fdf6ec; color: #e6a23c; }
.vital-weight { background: #f0f9eb; color: #67c23a; font-size: 11px; padding: 1px 6px; border-radius: 3px; }
.lf-notes { font-size: 11px; color: #909399; margin-top: 2px; }

/* 历史随访 */
.history-list { display: flex; flex-direction: column; gap: 2px; }
.history-item {
  display: flex; align-items: center; gap: 6px;
  padding: 3px 8px; background: #fafafa; border-radius: 4px; font-size: 12px;
}
.hi-date { color: #606266; font-weight: 500; min-width: 72px; }
.hi-type { color: #909399; font-size: 11px; }
.hi-visitor { color: #c0c4cc; font-size: 11px; margin-left: auto; }

/* 通话面板 */
.call-panel-wrapper { border: 1px solid #ebeef5; border-radius: 6px; background: #fafafa; overflow: hidden; }

/* 麦克风录音面板 */
.mic-record-panel { border-top: 1px solid #ebeef5; }
.mic-idle {
  padding: 8px 12px; display: flex; align-items: center; justify-content: center;
  gap: 4px; cursor: pointer; transition: all 0.15s;
}
.mic-idle:hover { background: #FFF7ED; }
.mic-hint { font-size: 11px; color: #F97316; }

.mic-active { padding: 8px 10px; }
.mic-status-row { display: flex; align-items: center; gap: 6px; margin-bottom: 6px; }
.mic-pulse { width: 6px; height: 6px; border-radius: 50%; background: #f56c6c; animation: mic-blink 1s infinite; }
.mic-pulse.paused { background: #e6a23c; animation: none; }
@keyframes mic-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
.mic-status-text { font-size: 11px; font-weight: 600; color: #f56c6c; }
.mic-pulse.paused + .mic-status-text { color: #e6a23c; }
.mic-duration { font-size: 12px; font-weight: 600; color: #303133; font-variant-numeric: tabular-nums; }
.mic-volume-bar { flex: 1; height: 3px; background: #ebeef5; border-radius: 2px; overflow: hidden; }
.mic-volume-fill { height: 100%; background: linear-gradient(90deg, #67c23a, #e6a23c, #f56c6c); border-radius: 2px; transition: width 0.1s; }
.mic-controls { display: flex; gap: 6px; margin-bottom: 6px; }

/* 实时转写滚动区域 */
.mic-transcript-live { background: #0d1117; border-radius: 4px; padding: 6px 0; margin-top: 6px; }
.mic-transcript-header { display: flex; align-items: center; justify-content: space-between; padding: 0 10px 4px; border-bottom: 1px solid #1b2332; }
.mic-transcript-label { font-size: 10px; color: #8b949e; font-weight: 600; letter-spacing: 0.5px; }
.mic-transcript-count { font-size: 10px; color: #484f58; font-variant-numeric: tabular-nums; }
.mic-transcript-scroll { max-height: 120px; overflow-y: auto; padding: 4px 0; scroll-behavior: smooth; }
.mic-transcript-scroll::-webkit-scrollbar { width: 3px; }
.mic-transcript-scroll::-webkit-scrollbar-thumb { background: #30363d; border-radius: 2px; }
.mic-transcript-scroll::-webkit-scrollbar-track { background: transparent; }

.asr-line-item { display: flex; align-items: flex-start; gap: 6px; padding: 2px 10px; transition: background 0.2s; }
.asr-line-item:hover { background: #161b22; }
.asr-line-idx { font-size: 10px; color: #484f58; min-width: 14px; text-align: right; line-height: 1.6; font-variant-numeric: tabular-nums; flex-shrink: 0; }
.asr-line-text { font-size: 12px; color: #c9d1d9; line-height: 1.6; word-break: break-all; }
.asr-line-current .asr-line-text { color: #58a6ff; }
.asr-cursor { animation: cursor-blink 0.8s step-end infinite; color: #58a6ff; font-weight: 300; }
@keyframes cursor-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }

.asr-line-enter-active { transition: all 0.3s ease-out; }
.asr-line-enter-from { opacity: 0; transform: translateY(8px); }
.asr-line-move { transition: transform 0.3s ease; }

.mic-done { padding: 8px 10px; }
.mic-extracting { display: flex; align-items: center; gap: 4px; font-size: 11px; color: #F97316; justify-content: center; padding: 6px 0; }
.mic-done-row { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; }
.mic-duration-final { font-size: 11px; color: #909399; white-space: nowrap; }
.mic-extract-ok, .mic-extract-err { margin-bottom: 4px; display: flex; align-items: center; gap: 3px; font-size: 11px; }
.mic-extract-ok { color: #67c23a; }
.mic-extract-err { color: #f56c6c; }

.audio-upload-zone {
  padding: 8px 12px; border-top: 1px dashed #dcdfe6;
  display: flex; align-items: center; justify-content: center;
  gap: 4px; cursor: pointer; transition: all 0.15s;
}
.audio-upload-zone:hover { background: #FFF7ED; }
.audio-upload-zone.drag-over { background: #FFEDD5; border-top-color: #F97316; }
.upload-hint { font-size: 11px; color: #909399; }

.voice-progress { margin-top: 8px; text-align: center; }
.progress-hint { font-size: 11px; color: #909399; margin-top: 4px; animation: pulse 1.5s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }

.transcript-box { margin-top: 8px; }
.voice-failed { margin-top: 8px; }

/* 通话记录 */
.call-list { display: flex; flex-direction: column; gap: 3px; }
.call-item-wrap { background: #fafafa; border-radius: 4px; overflow: hidden; }
.call-item { display: flex; align-items: center; gap: 6px; font-size: 12px; padding: 4px 8px; }
.call-time { color: #606266; font-size: 11px; }
.call-dur { color: #909399; font-size: 11px; }
.call-operator { color: #c0c4cc; font-size: 11px; margin-left: auto; }
.call-audio-player { padding: 2px 8px 6px; }

/* 计划 */
.plan-mini { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; padding: 4px 8px; background: #fafafa; border-radius: 4px; }
.plan-info { flex: 1; min-width: 0; }
.plan-mini-name { font-size: 12px; font-weight: 600; color: #303133; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.plan-detail-row { display: flex; align-items: center; gap: 4px; margin-top: 1px; }
.plan-next { font-size: 10px; color: #909399; }
.plan-mini-text { font-size: 11px; color: #909399; white-space: nowrap; min-width: 28px; text-align: right; }

/* 注意事项 */
.notice-grid { display: flex; flex-direction: column; gap: 3px; }
.notice-item { display: flex; gap: 6px; padding: 4px 8px; background: #fafafa; border-radius: 4px; font-size: 12px; border-left: 2px solid #c0c4cc; }
.notice-allergy { border-left-color: #f56c6c; background: #fef0f0; }
.notice-label { font-weight: 600; color: #606266; white-space: nowrap; }
.notice-val { color: #909399; }

/* ===== 右栏 ===== */
.mode-selector { padding: 6px 12px; border-bottom: 1px solid #f0f0f0; display: flex; justify-content: center; }
.form-scroll { flex: 1; overflow-y: auto; padding: 10px 14px; }

/* compact-form: label-position="top" 紧凑模式 */
.compact-form :deep(.el-form-item) { margin-bottom: 10px; }
.compact-form :deep(.el-form-item__label) {
  font-size: 12px; line-height: 20px; padding-bottom: 2px; color: #606266; font-weight: 500;
}
.compact-form :deep(.el-input__inner),
.compact-form :deep(.el-textarea__inner) { font-size: 13px; }
.compact-form :deep(.el-input-number) { width: 100%; }
.compact-form :deep(.el-row) { margin-bottom: 0; }

/* 表单分区标题 */
.form-section-title {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600; color: #303133;
  padding: 5px 0; margin: 6px 0 8px;
  border-bottom: 1px solid #ebeef5;
}
.form-section-title:first-child { margin-top: 0; }
.form-section-title .el-icon { font-size: 15px; color: #F97316; }

/* 症状多选 */
.symptom-group { display: flex; flex-wrap: wrap; gap: 2px 0; }
.symptom-group :deep(.el-checkbox) { margin-right: 12px; margin-bottom: 4px; }
.symptom-group :deep(.el-checkbox__label) { font-size: 12px; padding-left: 4px; }

/* 评估按钮组 */
.assessment-group :deep(.el-radio-button__inner) { padding: 5px 12px; }
.assessment-group :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) { color: #fff !important; }
.assessment-group :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner span) { color: #fff !important; }

/* 评分组件紧凑 */
.compact-form :deep(.el-rate) { height: 24px; line-height: 24px; }
.compact-form :deep(.el-rate__text) { font-size: 11px; margin-left: 4px; }

/* 用药依从按钮组 */
.compact-form :deep(.el-radio-group) { display: flex; flex-wrap: wrap; }
.compact-form :deep(.el-radio-button__inner) { font-size: 12px; }

.form-footer {
  padding: 8px 12px; border-top: 1px solid #ebeef5;
  display: flex; justify-content: flex-end; gap: 6px;
}

/* ===== 实时提取动画 ===== */

/* 进度条提取中状态 */
.guide-extracting { border-color: #FDBA74; }

/* 进度条步骤闪烁 */
.guide-step.flash .guide-dot {
  animation: step-flash 0.6s ease-in-out 3;
  background: #e6a23c !important;
  color: #fff !important;
  box-shadow: 0 0 0 4px rgba(230,162,60,0.3);
}
.guide-step.flash .guide-step-name {
  color: #e6a23c !important;
  font-weight: 700 !important;
}

@keyframes step-flash {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.3); }
}

/* 检测通知徽章 */
.detect-notifications {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  min-height: 0;
  margin-bottom: 4px;
  padding: 0 4px;
}
.detect-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 10px;
  white-space: nowrap;
}
.detect-bp { background: #fef0f0; color: #f56c6c; }
.detect-glucose { background: #fdf6ec; color: #e6a23c; }
.detect-weight { background: #f0f9eb; color: #67c23a; }
.detect-hr { background: #FFF7ED; color: #F97316; }
.detect-symptom { background: #fef0f0; color: #f56c6c; }
.detect-lifestyle { background: #f0f9eb; color: #67c23a; }
.detect-med { background: #FFF7ED; color: #F97316; }
.detect-assess { background: #fdf6ec; color: #e6a23c; }
.detect-default { background: #f5f7fa; color: #606266; }

/* 通知进入/退出动画 */
.detect-notify-enter-active { transition: all 0.4s ease-out; }
.detect-notify-leave-active { transition: all 0.3s ease-in; }
.detect-notify-enter-from { opacity: 0; transform: translateY(-8px) scale(0.8); }
.detect-notify-leave-to { opacity: 0; transform: scale(0.7); }
.detect-notify-move { transition: transform 0.3s ease; }

/* 表单字段闪烁高亮 */
.field-flash {
  animation: field-glow 0.5s ease-in-out 3;
  position: relative;
}
.field-flash::before {
  content: 'AI';
  position: absolute;
  top: -2px;
  right: 0;
  font-size: 9px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, #F97316, #67c23a);
  padding: 0 4px;
  border-radius: 6px;
  line-height: 14px;
  z-index: 10;
  animation: ai-badge-in 0.3s ease-out;
}

@keyframes field-glow {
  0% { background: transparent; }
  50% { background: #FFF7ED; }
  100% { background: transparent; }
}

@keyframes ai-badge-in {
  from { opacity: 0; transform: scale(0); }
  to { opacity: 1; transform: scale(1); }
}
</style>
