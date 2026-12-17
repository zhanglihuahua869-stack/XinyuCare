<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onBeforeUnmount, onMounted, ref } from "vue";
import { getAiStatusApi } from "@/api/system";
import {
  evaluateWearableAiApi,
  getRealtimeVitalsApi,
  getScenariosApi,
  getWearableHistoryApi,
  switchMockSessionApi,
} from "@/api/wearable";
import AppTopNav from "@/components/layout/AppTopNav.vue";
import ScenarioSimulatorBar from "@/components/smartband/ScenarioSimulatorBar.vue";
import VitalsOverviewCards from "@/components/smartband/VitalsOverviewCards.vue";
import VitalsTrendCharts, { type StreamSample } from "@/components/smartband/VitalsTrendCharts.vue";
import WearableAiReport from "@/components/smartband/WearableAiReport.vue";
import AiGatewayStatusDrawer from "@/components/system/AiGatewayStatusDrawer.vue";
import { useAuthStore } from "@/stores/auth";
import type { AIStatusResult } from "@/types/system";
import type {
  ScenarioCode,
  ScenarioOption,
  WearableAiReport as WearableAiReportType,
  WearableDailyItem,
  WearableRealtimePoint,
} from "@/types/wearable";

const authStore = useAuthStore();

const scenarios = ref<ScenarioOption[]>([]);
const activeScenario = ref<ScenarioCode>("normal");
const realtime = ref<WearableRealtimePoint | null>(null);
const streamSamples = ref<StreamSample[]>([]);
const historyItems = ref<WearableDailyItem[]>([]);
const historyDays = ref<number>(30);
const report = ref<WearableAiReportType | null>(null);

const loadingData = ref<boolean>(false);
const switching = ref<boolean>(false);
const evaluating = ref<boolean>(false);
const isLiveRunning = ref<boolean>(true);

const aiDrawerVisible = ref<boolean>(false);
const aiStatusLoading = ref<boolean>(false);
const aiStatusData = ref<AIStatusResult | null>(null);

let pollTimer: number | null = null;

const pullRealtimeOnce = async (): Promise<void> => {
  const pt = await getRealtimeVitalsApi(activeScenario.value);
  realtime.value = pt;
  const label = new Date(pt.timestamp).toLocaleTimeString("zh-CN", { hour12: false });
  streamSamples.value = [
    ...streamSamples.value.slice(-19),
    { timeLabel: label, heartRate: pt.heart_rate, stressLevel: pt.stress_level },
  ];
};

const loadAll = async (): Promise<void> => {
  loadingData.value = true;
  try {
    await authStore.loadProfile();
    const [scList, historyRes] = await Promise.all([
      getScenariosApi(),
      getWearableHistoryApi(historyDays.value),
    ]);
    scenarios.value = scList;
    activeScenario.value = historyRes.scenario;
    historyItems.value = historyRes.items;
    await pullRealtimeOnce();
  } finally {
    loadingData.value = false;
  }
};

const handleSwitchScenario = async (code: ScenarioCode): Promise<void> => {
  switching.value = true;
  try {
    const res = await switchMockSessionApi(code, historyDays.value);
    activeScenario.value = res.scenario;
    historyItems.value = res.items;
    streamSamples.value = [];
    report.value = null;
    await pullRealtimeOnce();
    ElMessage.success(`已切换演示剧本，曲线与体征已更新`);
  } finally {
    switching.value = false;
  }
};

const handleChangeDays = async (days: number): Promise<void> => {
  historyDays.value = days;
  const res = await getWearableHistoryApi(days);
  historyItems.value = res.items;
};

const handleRunEvaluate = async (): Promise<void> => {
  evaluating.value = true;
  try {
    report.value = await evaluateWearableAiApi(7, activeScenario.value);
    ElMessage.success("AI 健康评估报告已生成");
  } finally {
    evaluating.value = false;
  }
};

const handleOpenAiStatus = async (): Promise<void> => {
  aiDrawerVisible.value = true;
  aiStatusLoading.value = true;
  try {
    aiStatusData.value = await getAiStatusApi();
  } finally {
    aiStatusLoading.value = false;
  }
};

const startPolling = (): void => {
  if (pollTimer !== null) window.clearInterval(pollTimer);
  pollTimer = window.setInterval(() => {
    if (isLiveRunning.value) {
      void pullRealtimeOnce();
    }
  }, 2500);
};

const handleToggleStream = (): void => {
  isLiveRunning.value = !isLiveRunning.value;
};

onMounted(async () => {
  await loadAll();
  startPolling();
});

onBeforeUnmount(() => {
  if (pollTimer !== null) window.clearInterval(pollTimer);
});
</script>

<template>
  <div class="min-h-screen bg-slate-50 pb-12">
    <AppTopNav />

    <main class="mx-auto max-w-7xl space-y-5 px-4 pt-5">
      <ScenarioSimulatorBar
        :scenarios="scenarios"
        :active-scenario="activeScenario"
        :device-name="realtime?.device_name ?? ''"
        :is-live-running="isLiveRunning"
        :switching="switching"
        @switch-scenario="handleSwitchScenario"
        @toggle-stream="handleToggleStream"
        @open-ai-status="handleOpenAiStatus"
      />

      <VitalsOverviewCards :realtime="realtime" :loading="loadingData" />

      <VitalsTrendCharts
        :stream-samples="streamSamples"
        :history-items="historyItems"
        :days="historyDays"
        @change-days="handleChangeDays"
      />

      <WearableAiReport
        :report="report"
        :evaluating="evaluating"
        @run-evaluate="handleRunEvaluate"
      />
    </main>

    <AiGatewayStatusDrawer
      v-model:visible="aiDrawerVisible"
      :status-data="aiStatusData"
      :loading="aiStatusLoading"
    />
  </div>
</template>
