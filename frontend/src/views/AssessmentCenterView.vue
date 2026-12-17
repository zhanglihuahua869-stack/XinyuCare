<script setup lang="ts">
import { ElMessage } from "element-plus";
import { computed, onMounted, ref } from "vue";
import {
  getAssessmentHistoryApi,
  getScaleTemplatesApi,
  runFusionAssessmentApi,
} from "@/api/assessment";
import ExpressionCapturePanel from "@/components/assessment/ExpressionCapturePanel.vue";
import FusionReportView from "@/components/assessment/FusionReportView.vue";
import HtpDrawingPanel from "@/components/assessment/HtpDrawingPanel.vue";
import ScaleChatPanel from "@/components/assessment/ScaleChatPanel.vue";
import VoiceInputPanel from "@/components/assessment/VoiceInputPanel.vue";
import AppTopNav from "@/components/layout/AppTopNav.vue";
import type {
  AssessmentResult,
  ModalityAnalysisResult,
  ScaleRecordResult,
  ScaleTemplate,
} from "@/types/assessment";

const activeTab = ref<string>("scale");
const templates = ref<ScaleTemplate[]>([]);
const scaleRecord = ref<ScaleRecordResult | null>(null);
const expressionRes = ref<ModalityAnalysisResult | null>(null);
const htpRes = ref<ModalityAnalysisResult | null>(null);
const voiceRes = ref<ModalityAnalysisResult | null>(null);
const includeWearable = ref<boolean>(true);

const latestReport = ref<AssessmentResult | null>(null);
const historyList = ref<AssessmentResult[]>([]);
const historyTotal = ref<number>(0);
const page = ref<number>(1);
const pageSize = 5;
const fusing = ref<boolean>(false);
const loadingHistory = ref<boolean>(false);

const completedCount = computed<number>(
  () =>
    Number(Boolean(scaleRecord.value)) +
    Number(Boolean(expressionRes.value)) +
    Number(Boolean(htpRes.value)) +
    Number(Boolean(voiceRes.value))
);

const loadInitial = async (): Promise<void> => {
  loadingHistory.value = true;
  try {
    const [tpls, hist] = await Promise.all([
      getScaleTemplatesApi(),
      getAssessmentHistoryApi(page.value, pageSize),
    ]);
    templates.value = tpls;
    historyList.value = hist.items;
    historyTotal.value = hist.total;
    if (!latestReport.value && hist.items.length > 0) {
      latestReport.value = hist.items[0];
    }
  } finally {
    loadingHistory.value = false;
  }
};

const handlePageChange = async (newPage: number): Promise<void> => {
  page.value = newPage;
  loadingHistory.value = true;
  try {
    const hist = await getAssessmentHistoryApi(newPage, pageSize);
    historyList.value = hist.items;
    historyTotal.value = hist.total;
  } finally {
    loadingHistory.value = false;
  }
};

const handleRunFusion = async (): Promise<void> => {
  if (completedCount.value === 0) {
    ElMessage.warning("请至少完成 1 项检测模态（如量表或画作）再发起融合评估");
    return;
  }
  fusing.value = true;
  try {
    latestReport.value = await runFusionAssessmentApi({
      scale_record_id: scaleRecord.value?.id,
      expression_result: expressionRes.value,
      htp_result: htpRes.value,
      voice_result: voiceRes.value,
      include_wearable: includeWearable.value,
    });
    ElMessage.success("多模态融合报告生成成功");
    await handlePageChange(1);
  } finally {
    fusing.value = false;
  }
};

onMounted(() => {
  void loadInitial();
});
</script>

<template>
  <div class="min-h-screen bg-slate-50 pb-12">
    <AppTopNav />

    <main class="mx-auto max-w-7xl space-y-5 px-4 pt-5">
      <section class="rounded-2xl bg-gradient-to-r from-violet-600 to-indigo-600 p-5 text-white shadow-md">
        <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div>
            <h1 class="text-xl font-bold">多模态心理检测与融合评估中心</h1>
            <p class="mt-1 text-xs text-white/85">
              支持标准化量表、面部微表情、HTP 房树人绘画、语音倾诉与手环体征交叉印证（至少完成 1 项即可融合）
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-3">
            <el-checkbox v-model="includeWearable" class="!text-white">联动近期手环体征</el-checkbox>
            <el-button type="warning" :loading="fusing" @click="handleRunFusion">
              发起多模态融合评估 ({{ completedCount }}/4)
            </el-button>
          </div>
        </div>
      </section>

      <section class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <el-tabs v-model="activeTab">
          <el-tab-pane :label="scaleRecord ? '1. 量表测评 ✓' : '1. 量表测评'" name="scale">
            <ScaleChatPanel :templates="templates" @completed="(r) => (scaleRecord = r)" />
          </el-tab-pane>
          <el-tab-pane :label="expressionRes ? '2. 表情识别 ✓' : '2. 表情识别'" name="expression">
            <ExpressionCapturePanel @completed="(r) => (expressionRes = r)" />
          </el-tab-pane>
          <el-tab-pane :label="htpRes ? '3. HTP 绘画 ✓' : '3. HTP 绘画'" name="htp">
            <HtpDrawingPanel @completed="(r) => (htpRes = r)" />
          </el-tab-pane>
          <el-tab-pane :label="voiceRes ? '4. 语音倾诉 ✓' : '4. 语音倾诉'" name="voice">
            <VoiceInputPanel @completed="(r) => (voiceRes = r)" />
          </el-tab-pane>
        </el-tabs>
      </section>

      <FusionReportView :report="latestReport" />

      <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 class="mb-3 text-base font-bold text-slate-900">历史多模态评估档案</h3>
        <el-table v-loading="loadingHistory" :data="historyList" stripe class="w-full">
          <el-table-column prop="headline" label="评估结论" min-width="200" />
          <el-table-column prop="overall_score" label="综合分" width="90" />
          <el-table-column label="融合模态" min-width="180">
            <template #default="{ row }">
              <span>{{ (row as AssessmentResult).modalities_used.join(", ") }}</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="110">
            <template #default="{ row }">
              <el-button link type="primary" size="small" @click="latestReport = row as AssessmentResult">
                查看雷达图
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        <div class="mt-3 flex justify-end">
          <el-pagination
            background
            layout="prev, pager, next"
            :total="historyTotal"
            :page-size="pageSize"
            :current-page="page"
            @current-change="handlePageChange"
          />
        </div>
      </section>
    </main>
  </div>
</template>
