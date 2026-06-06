<template>
  <div class="tcm-preventive">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="page-title">中医治未病指导</span>
        </div>
      </template>

      <!-- 分类 Tabs -->
      <el-tabs v-model="activeTab">
        <!-- 体质辨识 -->
        <el-tab-pane label="体质辨识" name="constitution">
          <el-row :gutter="16">
            <el-col :span="8" :xs="12" v-for="item in constitutionArticles" :key="item.id">
              <el-card shadow="hover" class="article-card">
                <template #header>
                  <div class="article-header">
                    <el-tag :type="item.tagType || undefined" size="small">{{ item.category }}</el-tag>
                    <span class="article-date">{{ item.date }}</span>
                  </div>
                </template>
                <h3 class="article-title">{{ item.title }}</h3>
                <p class="article-desc">{{ item.description }}</p>
                <div class="article-footer">
                  <el-button type="primary" text size="small" @click="viewArticle(item)">查看详情</el-button>
                  <span class="article-views">{{ item.views }} 次浏览</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 养生保健 -->
        <el-tab-pane label="养生保健" name="wellness">
          <el-row :gutter="16">
            <el-col :span="8" :xs="12" v-for="item in wellnessArticles" :key="item.id">
              <el-card shadow="hover" class="article-card">
                <template #header>
                  <div class="article-header">
                    <el-tag :type="item.tagType || undefined" size="small">{{ item.category }}</el-tag>
                    <span class="article-date">{{ item.date }}</span>
                  </div>
                </template>
                <h3 class="article-title">{{ item.title }}</h3>
                <p class="article-desc">{{ item.description }}</p>
                <div class="article-footer">
                  <el-button type="primary" text size="small" @click="viewArticle(item)">查看详情</el-button>
                  <span class="article-views">{{ item.views }} 次浏览</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 食疗方案 -->
        <el-tab-pane label="食疗方案" name="diet_therapy">
          <el-row :gutter="16">
            <el-col :span="8" :xs="12" v-for="item in dietTherapyArticles" :key="item.id">
              <el-card shadow="hover" class="article-card">
                <template #header>
                  <div class="article-header">
                    <el-tag :type="item.tagType || undefined" size="small">{{ item.category }}</el-tag>
                    <span class="article-date">{{ item.date }}</span>
                  </div>
                </template>
                <h3 class="article-title">{{ item.title }}</h3>
                <p class="article-desc">{{ item.description }}</p>
                <div class="article-footer">
                  <el-button type="primary" text size="small" @click="viewArticle(item)">查看详情</el-button>
                  <span class="article-views">{{ item.views }} 次浏览</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>

        <!-- 穴位推荐 -->
        <el-tab-pane label="穴位推荐" name="acupoints">
          <el-row :gutter="16">
            <el-col :span="8" :xs="12" v-for="item in acupointArticles" :key="item.id">
              <el-card shadow="hover" class="article-card">
                <template #header>
                  <div class="article-header">
                    <el-tag :type="item.tagType || undefined" size="small">{{ item.category }}</el-tag>
                    <span class="article-date">{{ item.date }}</span>
                  </div>
                </template>
                <h3 class="article-title">{{ item.title }}</h3>
                <p class="article-desc">{{ item.description }}</p>
                <div class="article-footer">
                  <el-button type="primary" text size="small" @click="viewArticle(item)">查看详情</el-button>
                  <span class="article-views">{{ item.views }} 次浏览</span>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 文章详情弹窗 -->
    <el-drawer v-model="articleDialogVisible" :title="currentArticle?.title" size="640px" direction="rtl" destroy-on-close>
      <template v-if="currentArticle">
        <div class="article-detail-meta">
          <el-tag :type="currentArticle.tagType || undefined" size="small">{{ currentArticle.category }}</el-tag>
          <span class="meta-text">发布日期: {{ currentArticle.date }}</span>
          <span class="meta-text">浏览: {{ currentArticle.views }} 次</span>
        </div>
        <el-divider />
        <div class="article-detail-content">
          <p v-for="(para, idx) in currentArticle.fullContent" :key="idx" class="content-paragraph">{{ para }}</p>
        </div>
        <div v-if="currentArticle.tags && currentArticle.tags.length > 0" class="article-detail-tags">
          <span style="color: #909399; font-size: 13px; margin-right: 8px">相关标签:</span>
          <el-tag v-for="t in currentArticle.tags" :key="t" size="small" style="margin-right: 6px" effect="plain">{{ t }}</el-tag>
        </div>
      </template>
      <template #footer>
        <el-button @click="articleDialogVisible = false">关闭</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

interface TcmArticle {
  id: number
  title: string
  category: string
  tagType: string
  description: string
  date: string
  views: number
  fullContent: string[]
  tags: string[]
}

const activeTab = ref('constitution')
const articleDialogVisible = ref(false)
const currentArticle = ref<TcmArticle | null>(null)

const constitutionArticles = ref<TcmArticle[]>([
  {
    id: 101, title: '气虚体质的辨识与调养', category: '气虚质', tagType: 'warning', date: '2026-02-25', views: 328,
    description: '气虚体质者常感疲乏无力、气短懒言、容易出汗，了解如何通过中医方法进行调养。',
    fullContent: [
      '气虚体质是中医九种体质之一，主要表现为元气不足，以疲乏、气短、自汗等气虚表现为主要特征。',
      '辨识要点：平素语音低弱，气短懒言，容易疲乏，精神不振，易出汗。舌淡红，舌边有齿痕，脉弱。',
      '调养方法：饮食宜平性偏温、健脾益气之品，如山药、大枣、莲子、粳米等。避免生冷寒凉食物。',
      '推荐运动：太极拳、八段锦等柔和运动，避免大汗淋漓的剧烈运动。',
      '推荐方剂：四君子汤加减，可日常饮用黄芪大枣茶。'
    ],
    tags: ['气虚', '体质辨识', '四君子汤', '养生']
  },
  {
    id: 102, title: '阳虚体质的冬季保养指南', category: '阳虚质', tagType: 'danger', date: '2026-02-20', views: 256,
    description: '阳虚体质者畏寒怕冷、手足不温，冬季更需特别注意保养，本文提供全面的调理建议。',
    fullContent: [
      '阳虚体质以畏寒怕冷、手足不温为主要特征，是阳气不足的表现。',
      '冬季保养要点：注意保暖，尤其是腰部和膝盖。可用艾灸温阳，重点灸关元、命门、足三里等穴位。',
      '饮食调理：多食温阳散寒之品，如羊肉、生姜、桂圆等。忌食生冷寒凉。',
      '起居调摄：早睡晚起，避免在寒冷时段外出。居室宜温暖。'
    ],
    tags: ['阳虚', '冬季养生', '艾灸', '温阳']
  },
  {
    id: 103, title: '阴虚体质的夏季调理', category: '阴虚质', tagType: '', date: '2026-02-18', views: 198,
    description: '阴虚体质者手足心热、口燥咽干，夏季如何避免阴液进一步耗伤是关键。',
    fullContent: [
      '阴虚体质主要表现为阴液亏少，以口燥咽干、手足心热等虚热表现为主。',
      '夏季调理重点：避免暴晒和剧烈运动导致大量出汗。',
      '饮食宜甘凉滋润：如百合、银耳、枸杞、梨、藕等。少食辛辣燥热之品。',
      '推荐方剂：六味地黄丸加减。日常可饮用麦冬枸杞茶。'
    ],
    tags: ['阴虚', '夏季养生', '滋阴', '六味地黄丸']
  },
  {
    id: 104, title: '痰湿体质的饮食禁忌', category: '痰湿质', tagType: 'info', date: '2026-02-15', views: 285,
    description: '痰湿体质者形体肥胖、腹部肥满，合理饮食是改善体质的关键措施。',
    fullContent: [
      '痰湿体质以形体肥胖、腹部肥满松软为主要特征，多因脾失健运、水湿内停所致。',
      '饮食禁忌：忌肥甘厚腻、甜食、冷饮。少食多餐，细嚼慢咽。',
      '宜食之品：薏苡仁、冬瓜、荷叶、山楂、陈皮等健脾利湿之品。',
      '生活调理：加强运动，尤其是有氧运动。避免久坐不动和过度安逸。'
    ],
    tags: ['痰湿', '饮食', '健脾利湿', '减重']
  },
  {
    id: 105, title: '湿热体质的日常保健', category: '湿热质', tagType: 'danger', date: '2026-02-12', views: 172,
    description: '湿热体质者面垢油光、易生痤疮，了解如何清利湿热、改善体质。',
    fullContent: [
      '湿热体质以面垢油光、口苦口干、身重困倦为主要特征。',
      '日常保健：饮食宜清淡，多食苦瓜、绿豆、薏仁等清热利湿食物。',
      '避免：饮酒、辛辣油腻食物。注意居住环境通风干燥。',
      '推荐茶饮：菊花茶、薏仁红豆水、金银花茶。'
    ],
    tags: ['湿热', '清热利湿', '保健']
  },
  {
    id: 106, title: '平和体质的养生之道', category: '平和质', tagType: 'success', date: '2026-02-08', views: 340,
    description: '平和体质是最理想的体质状态，如何维持和巩固平和体质，做到未病先防。',
    fullContent: [
      '平和体质是中医体质分类中最健康的一种，表现为阴阳气血调和、脏腑功能正常。',
      '养生要点：顺应四时变化，春夏养阳、秋冬养阴。',
      '饮食均衡：五谷为养、五果为助、五畜为益、五菜为充，不偏食。',
      '情志调摄：保持心情舒畅，适当运动，劳逸结合。',
      '定期体检：虽然体质好，也要定期检查，早发现早干预。'
    ],
    tags: ['平和质', '未病先防', '四季养生']
  },
])

const wellnessArticles = ref<TcmArticle[]>([
  {
    id: 201, title: '八段锦入门教程与功效', category: '导引术', tagType: 'success', date: '2026-02-26', views: 520,
    description: '八段锦是中国传统保健功法，动作简单易学，适合各年龄段人群日常练习。',
    fullContent: [
      '八段锦是一种古老的中国传统健身功法，由八个动作组成，每个动作对应不同的脏腑调理功能。',
      '第一式：两手托天理三焦 - 调理三焦气机，舒展全身。',
      '第二式：左右开弓似射雕 - 增强心肺功能，锻炼上肢力量。',
      '练习要点：动作要缓慢柔和，配合呼吸，每天早晚各练习一次，每次约15-20分钟。',
      '适宜人群：老年人、慢病患者、办公族均可练习，强度可根据个人情况调整。'
    ],
    tags: ['八段锦', '导引术', '养生功法']
  },
  {
    id: 202, title: '四季养生饮食原则', category: '饮食养生', tagType: 'warning', date: '2026-02-22', views: 382,
    description: '中医讲究顺应四时饮食，不同季节应选择不同性味的食物来养护身体。',
    fullContent: [
      '春季养生：宜食辛甘发散之品，如韭菜、豆芽、香椿等，助阳气升发。',
      '夏季养生：宜食清淡甘凉之品，如绿豆、西瓜、苦瓜等，清热消暑。',
      '秋季养生：宜食滋阴润燥之品，如梨、百合、银耳等，养阴防燥。',
      '冬季养生：宜食温热滋补之品，如羊肉、核桃、栗子等，温阳散寒。'
    ],
    tags: ['四季养生', '饮食', '食疗']
  },
  {
    id: 203, title: '足浴养生法与配方推荐', category: '外治法', tagType: '', date: '2026-02-18', views: 295,
    description: '足浴是简单有效的中医养生方法，不同配方可针对不同健康问题进行调理。',
    fullContent: [
      '足浴养生源于中医"上病下治"的理论，足部有众多经络穴位，泡脚可促进气血运行。',
      '基础配方：艾叶30g、生姜20g，适用于日常保健，温阳散寒。',
      '助眠配方：酸枣仁30g、夜交藤30g、合欢皮20g，适用于失眠多梦者。',
      '活血配方：红花15g、当归20g、川芎15g，适用于手足冰凉、血液循环不佳者。',
      '注意事项：水温38-42度为宜，时间15-30分钟。糖尿病患者需注意水温，避免烫伤。'
    ],
    tags: ['足浴', '外治法', '养生']
  },
  {
    id: 204, title: '太极拳对慢病患者的益处', category: '运动养生', tagType: 'success', date: '2026-02-15', views: 248,
    description: '太极拳是适合慢病患者的低强度运动，研究表明对血压、血糖控制有积极作用。',
    fullContent: [
      '太极拳动作缓慢柔和、连绵不断，强调以意导气、以气运身，是极佳的慢病康复运动。',
      '降压效果：研究显示，坚持太极拳练习12周可使收缩压平均下降8-10mmHg。',
      '降糖效果：规律练习可改善胰岛素敏感性，有助于血糖控制。',
      '建议：每次练习30-45分钟，每周3-5次。初学者建议在专业指导下学习。'
    ],
    tags: ['太极拳', '慢病康复', '运动养生']
  },
  {
    id: 205, title: '中医情志养生与调摄', category: '情志养生', tagType: 'info', date: '2026-02-10', views: 186,
    description: '中医认为七情过激伤及五脏，情志调摄是养生防病的重要环节。',
    fullContent: [
      '中医七情：喜、怒、忧、思、悲、恐、惊，各对应不同脏腑。',
      '喜伤心、怒伤肝、忧思伤脾、悲伤肺、恐伤肾。过度的情志变化会导致气机紊乱。',
      '调摄方法：保持心态平和，可通过冥想、书法、品茶等方式修身养性。',
      '推荐：每日静坐10-15分钟，配合深呼吸，有助于情志调和。'
    ],
    tags: ['情志', '养生', '心理调适']
  },
  {
    id: 206, title: '经络拍打保健法', category: '经络养生', tagType: '', date: '2026-02-05', views: 310,
    description: '经络拍打是简便易行的自我保健方法，每天花几分钟就能疏通经络、促进健康。',
    fullContent: [
      '经络拍打通过叩击体表经络循行路线，刺激穴位，达到疏通经络、调和气血的效果。',
      '手太阴肺经拍打：从胸部中府穴沿手臂内侧拍至拇指，可改善呼吸系统功能。',
      '足阳明胃经拍打：从面部沿胸腹、大腿前侧拍至足趾，可健脾和胃。',
      '每条经络拍打3-5分钟，力度适中以皮肤微红为度。建议在午后或晚餐前进行。'
    ],
    tags: ['经络', '拍打', '保健']
  },
])

const dietTherapyArticles = ref<TcmArticle[]>([
  {
    id: 301, title: '糖尿病食疗方推荐', category: '消渴食疗', tagType: 'warning', date: '2026-02-24', views: 456,
    description: '中医将糖尿病归为"消渴"范畴，通过药食同源的食疗方辅助控制血糖。',
    fullContent: [
      '山药薏仁粥：山药50g、薏仁30g、粳米100g，益气健脾，适合脾虚型糖尿病患者。',
      '苦瓜排骨汤：苦瓜200g、排骨300g，清热降糖，适合湿热型糖尿病。',
      '黄芪枸杞茶：黄芪15g、枸杞10g，益气养阴，适合气阴两虚者日常饮用。',
      '注意：食疗为辅，不可替代药物治疗。需在医生指导下配合使用。'
    ],
    tags: ['糖尿病', '食疗', '消渴', '药膳']
  },
  {
    id: 302, title: '高血压养生药膳', category: '眩晕食疗', tagType: 'danger', date: '2026-02-20', views: 389,
    description: '高血压在中医属"眩晕""头痛"范畴，针对不同证型提供对应的药膳方案。',
    fullContent: [
      '天麻鱼头汤：天麻15g、鱼头1个，平肝息风，适合肝阳上亢型高血压。',
      '芹菜粥：鲜芹菜120g、粳米150g，清热平肝，适合日常降压保健。',
      '决明子菊花茶：决明子15g、菊花10g，清肝明目，适合肝火旺盛者。',
      '杜仲猪腰汤：杜仲15g、猪腰1对，补肾平肝，适合肝肾阴虚型高血压。'
    ],
    tags: ['高血压', '药膳', '平肝', '降压']
  },
  {
    id: 303, title: '失眠安神食疗方', category: '不寐食疗', tagType: 'info', date: '2026-02-16', views: 312,
    description: '中医治疗失眠讲究辨证施膳，不同原因导致的失眠有不同的食疗调理方法。',
    fullContent: [
      '酸枣仁汤：酸枣仁15g、茯神10g、知母6g，养血安神，适合心肝血虚型失眠。',
      '莲子百合粥：莲子30g、百合20g、粳米100g，养心安神，适合心脾两虚者。',
      '龙眼肉大枣汤：龙眼肉15g、大枣10枚，补益心脾，适合思虑过度导致的失眠。',
      '睡前避免饮茶、咖啡等兴奋性饮品，可饮用温热牛奶或蜂蜜水。'
    ],
    tags: ['失眠', '安神', '食疗', '不寐']
  },
  {
    id: 304, title: '脾胃虚弱调理食谱', category: '脾胃食疗', tagType: 'success', date: '2026-02-12', views: 278,
    description: '脾胃为后天之本，脾胃虚弱会影响全身气血生化，提供常用的健脾食疗方案。',
    fullContent: [
      '四神汤：山药、莲子、茯苓、芡实各30g，健脾祛湿，是经典的健脾药膳。',
      '山药红枣糕：山药200g、红枣100g、糯米粉适量，补脾养胃，老少咸宜。',
      '陈皮生姜茶：陈皮6g、生姜3片，理气和胃，适合脾胃气滞者。',
      '饮食调理原则：饮食定时定量，宜温热、软烂、易消化。避免生冷硬食。'
    ],
    tags: ['脾胃', '健脾', '食疗', '调理']
  },
  {
    id: 305, title: '补肾强骨药膳指南', category: '肾虚食疗', tagType: '', date: '2026-02-08', views: 245,
    description: '中医认为肾主骨、生髓，肾虚者易骨质疏松，通过药膳补肾强骨。',
    fullContent: [
      '杜仲核桃粥：杜仲15g、核桃30g、粳米100g，补肾壮骨，适合肾虚腰痛者。',
      '黑芝麻糊：黑芝麻100g、糯米50g，补肝肾、润五脏，适合肝肾亏虚者。',
      '枸杞山药炖排骨：枸杞15g、山药30g、排骨300g，补肾健脾，适合日常滋补。',
      '注意：补肾食疗需分清阴虚还是阳虚，阴虚宜滋阴，阳虚宜温阳，不可盲目进补。'
    ],
    tags: ['补肾', '强骨', '药膳', '骨质疏松']
  },
  {
    id: 306, title: '冠心病患者养心食疗', category: '胸痹食疗', tagType: 'danger', date: '2026-02-05', views: 198,
    description: '冠心病中医称"胸痹"，通过活血化瘀、通阳散结的食疗方辅助治疗。',
    fullContent: [
      '丹参山楂茶：丹参15g、山楂15g，活血化瘀、消食降脂，适合冠心病日常保健。',
      '三七粉冲服：三七粉3g，每日一次温水冲服，活血散瘀，改善心脏血液循环。',
      '桂枝甘草汤：桂枝6g、甘草3g，温阳通脉，适合胸闷怕冷的阳虚型胸痹。',
      '饮食原则：低盐低脂，少食多餐，保持大便通畅，避免便秘时用力排便。'
    ],
    tags: ['冠心病', '胸痹', '活血化瘀', '养心']
  },
  {
    id: 307, title: '春季养肝食疗方案', category: '时令食疗', tagType: 'success', date: '2026-02-01', views: 356,
    description: '中医认为春应肝，春季是养肝的最佳时节，推荐几款简便有效的养肝食疗方。',
    fullContent: [
      '枸杞菊花茶：枸杞10g、菊花5g，养肝明目，适合日常饮用。',
      '猪肝菠菜汤：猪肝100g、菠菜200g，补肝血、养肝阴，适合肝血不足者。',
      '玫瑰花茶：玫瑰花5g，疏肝理气，适合肝气郁结、情绪不畅者。',
      '饮食宜增甘减酸：多食甘味食物如大枣、蜂蜜，适当减少酸味食物。'
    ],
    tags: ['春季', '养肝', '时令养生', '食疗']
  },
])

const acupointArticles = ref<TcmArticle[]>([
  {
    id: 401, title: '足三里穴 - 长寿保健第一穴', category: '保健穴', tagType: 'success', date: '2026-02-25', views: 580,
    description: '足三里是强壮保健的要穴，经常按揉或艾灸可增强体质、延年益寿。',
    fullContent: [
      '定位：外膝眼下3寸，胫骨前嵴外一横指处。',
      '功效：健脾和胃、扶正培元、调和气血、驱邪防病。',
      '按摩方法：用拇指指腹按揉，每次3-5分钟，每日2-3次。力度以酸胀感为宜。',
      '艾灸方法：温和灸15-20分钟，每周2-3次。民间有"常灸足三里，胜吃老母鸡"的说法。',
      '适应症：消化不良、胃痛、腹胀、疲乏、免疫力低下等。'
    ],
    tags: ['足三里', '保健', '长寿', '艾灸']
  },
  {
    id: 402, title: '合谷穴 - 止痛退热万能穴', category: '止痛穴', tagType: 'warning', date: '2026-02-22', views: 432,
    description: '合谷穴是手阳明大肠经的原穴，善于止痛退热，被称为人体的"止痛片"。',
    fullContent: [
      '定位：手背第1、2掌骨之间，约平第2掌骨中点处。简便取穴：将拇指和食指合拢，肌肉隆起最高点即是。',
      '功效：镇痛止痛、清热解表、通经活络。',
      '按摩方法：用对侧拇指按揉，每次2-3分钟。力度稍重，以有明显酸胀感为佳。',
      '适应症：头痛、牙痛、咽喉肿痛、发热、面部疾患、上肢疼痛麻木。',
      '注意：孕妇慎用合谷穴，有催产之效。'
    ],
    tags: ['合谷', '止痛', '退热', '大肠经']
  },
  {
    id: 403, title: '内关穴 - 宁心安神调心要穴', category: '安神穴', tagType: 'info', date: '2026-02-18', views: 365,
    description: '内关穴是心包经的络穴，擅长宁心安神、理气和胃，对心悸失眠效果显著。',
    fullContent: [
      '定位：腕横纹上2寸，掌长肌腱与桡侧腕屈肌腱之间。',
      '功效：宁心安神、和胃降逆、理气止痛。',
      '按摩方法：用拇指按压，每次3-5分钟，可双侧交替进行。',
      '适应症：心悸、心律不齐、胸闷、恶心呕吐、失眠、晕车。',
      '日常保健：工作间隙按揉内关穴，可缓解心理紧张和焦虑。'
    ],
    tags: ['内关', '安神', '心悸', '失眠']
  },
  {
    id: 404, title: '涌泉穴 - 引火归元补肾要穴', category: '补肾穴', tagType: '', date: '2026-02-15', views: 298,
    description: '涌泉穴是肾经的井穴，位于足底，按摩涌泉可以补肾强身、引火归元。',
    fullContent: [
      '定位：足底前1/3与后2/3交界处凹陷中，卷足时足心最凹陷处。',
      '功效：滋阴益肾、引火归元、宁神开窍。',
      '按摩方法：每晚睡前搓涌泉穴，左右各100-200次，至足心发热为度。',
      '适应症：头晕头痛、失眠、咽干、腰膝酸软、高血压（辅助降压）。',
      '配合足浴效果更佳：泡脚后按摩涌泉穴，温肾助阳效果显著。'
    ],
    tags: ['涌泉', '补肾', '引火归元', '足底']
  },
  {
    id: 405, title: '三阴交穴 - 妇科养生第一穴', category: '养生穴', tagType: 'danger', date: '2026-02-10', views: 410,
    description: '三阴交是足三阴经的交会穴，对女性健康尤为重要，是妇科保健的首选穴位。',
    fullContent: [
      '定位：内踝尖上3寸，胫骨内侧面后缘。',
      '功效：健脾利湿、调补肝肾、活血通络、调经止痛。',
      '按摩方法：用拇指按揉，每次3-5分钟，力度以有酸胀感为宜。',
      '适应症：月经不调、痛经、失眠、消化不良、下肢水肿、更年期综合征。',
      '注意：孕妇禁用三阴交穴，有活血催产之效。'
    ],
    tags: ['三阴交', '妇科', '养生', '调经']
  },
  {
    id: 406, title: '百会穴 - 提神醒脑升阳要穴', category: '醒脑穴', tagType: 'success', date: '2026-02-06', views: 276,
    description: '百会穴位于头顶，为百脉之会，按摩百会可以提神醒脑、升阳举陷。',
    fullContent: [
      '定位：头顶正中线与两耳尖连线的交点处。',
      '功效：升阳举陷、益气固脱、醒脑开窍。',
      '按摩方法：用中指指腹按揉，或用掌心轻拍，每次2-3分钟。',
      '适应症：头痛、眩晕、失眠、健忘、脱肛、低血压、注意力不集中。',
      '办公保健：午后疲倦时按揉百会穴，配合深呼吸，可快速提神。'
    ],
    tags: ['百会', '醒脑', '升阳', '提神']
  },
  {
    id: 407, title: '太冲穴 - 疏肝解郁消气穴', category: '疏肝穴', tagType: 'warning', date: '2026-02-02', views: 342,
    description: '太冲穴是肝经的原穴，善于疏肝解郁、调畅气机，是调节情绪的重要穴位。',
    fullContent: [
      '定位：足背第1、2跖骨间隙的后方凹陷中。',
      '功效：疏肝理气、清热利湿、活血通络。',
      '按摩方法：用拇指沿骨间隙从前向后推揉，每次3-5分钟。',
      '适应症：头痛眩晕、口苦目赤、情绪急躁、胁肋疼痛、月经不调。',
      '配合合谷穴（四关穴）：同时按揉合谷和太冲，可以很好地调节全身气机。'
    ],
    tags: ['太冲', '疏肝', '解郁', '肝经']
  },
])

const viewArticle = (article: TcmArticle) => {
  currentArticle.value = article
  articleDialogVisible.value = true
}
</script>

<style scoped>
.tcm-preventive {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.article-card {
  margin-bottom: 16px;
  transition: all 0.3s;
  height: 220px;
  display: flex;
  flex-direction: column;
}

.article-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.1);
}

.article-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.article-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.article-date {
  font-size: 12px;
  color: #909399;
}

.article-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.article-desc {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  margin: 0;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.article-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #f0f0f0;
}

.article-views {
  font-size: 12px;
  color: #c0c4cc;
}

/* Article detail dialog */
.article-detail-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}

.meta-text {
  font-size: 13px;
  color: #909399;
}

.article-detail-content {
  padding: 0;
}

.content-paragraph {
  color: #606266;
  line-height: 1.8;
  font-size: 14px;
  margin: 0 0 12px 0;
  text-indent: 2em;
}

.article-detail-tags {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}
</style>
