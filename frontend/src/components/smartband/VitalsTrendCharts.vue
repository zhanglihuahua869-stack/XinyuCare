<script setup lang="ts">
import { ref, watch } from "vue";
import { useECharts } from "@/composables/useECharts";
import type { WearableDailyItem } from "@/types/wearable";

export interface StreamSample {
  timeLabel: string;
  heartRate: number;
  stressLevel: number;
}

const props = defineProps<{
  streamSamples: StreamSample[];
  historyItems: WearableDailyItem[];
  days: number;
}>();

const emit = defineEmits<{
  (e: "change-days", days: number): void;
}>();

const handleDaysChange = (value: string | number | boolean | undefined): void => {
  emit("change-days", Number(value));
};

const realtimeChartRef = ref<HTMLElement | null>(null);
const historyChartRef = ref<HTMLElement | null>(null);

const { setOption: setRealtimeOption } = useECharts(realtimeChartRef);
const { setOption: setHistoryOption } = useECharts(historyChartRef);

watch(
  () => props.streamSamples,
  (samples) => {
    setRealtimeOption({
      tooltip: { trigger: "axis" },
      legend: { data: ["实时心率 (bpm)", "实时压力指数"], top: 0 },
      grid: { left: 40, right: 40, top: 36, bottom: 26 },
      xAxis: { type: "category", data: samples.map((s) => s.timeLabel) },
      yAxis: [
        { type: "value", name: "心率", min: 50, max: 125 },
        { type: "value", name: "压力", min: 0, max: 100 },
      ],
      series: [
        {
          name: "实时心率 (bpm)",
          type: "line",
          smooth: true,
          showSymbol: false,
          data: samples.map((s) => s.heartRate),
          lineStyle: { color: "#e11d48", width: 2.5 },
          areaStyle: { color: "rgba(225, 29, 72, 0.08)" },
        },
        {
          name: "实时压力指数",
          type: "line",
          yAxisIndex: 1,
          smooth: true,
          showSymbol: false,
          data: samples.map((s) => s.stressLevel),
          lineStyle: { color: "#d97706", width: 2, type: "dashed" },
        },
      ],
    });
  },
  { deep: true, immediate: true }
);

watch(
  () => props.historyItems,
  (items) => {
    setHistoryOption({
      tooltip: { trigger: "axis" },
      legend: { data: ["日均压力", "夜间睡眠 (h)", "深睡 (h)"], top: 0 },
      grid: { left: 40, right: 40, top: 36, bottom: 26 },
      xAxis: { type: "category", data: items.map((i) => i.record_date.slice(5)) },
      yAxis: [
        { type: "value", name: "压力", min: 0, max: 100 },
        { type: "value", name: "小时", min: 0, max: 10 },
      ],
      series: [
        {
          name: "日均压力",
          type: "line",
          smooth: true,
          data: items.map((i) => i.stress_level),
          lineStyle: { color: "#f59e0b", width: 2.5 },
        },
        {
          name: "夜间睡眠 (h)",
          type: "bar",
          yAxisIndex: 1,
          barMaxWidth: 18,
          data: items.map((i) => i.sleep_hours),
          itemStyle: { color: "rgba(79, 70, 229, 0.65)", borderRadius: [4, 4, 0, 0] },
        },
        {
          name: "深睡 (h)",
          type: "bar",
          yAxisIndex: 1,
          barMaxWidth: 18,
          data: items.map((i) => i.deep_sleep_hours),
          itemStyle: { color: "rgba(16, 185, 129, 0.75)", borderRadius: [4, 4, 0, 0] },
        },
      ],
    });
  },
  { deep: true, immediate: true }
);
</script>

<template>
  <section class="grid grid-cols-1 gap-4 lg:grid-cols-2">
    <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div class="mb-2 flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">实时心率与压力波动（模拟流）</h3>
        <span class="text-xs text-slate-400">最近 20 帧平滑采样</span>
      </div>
      <div ref="realtimeChartRef" class="h-64 w-full" />
    </div>

    <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div class="mb-2 flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">多日压力负荷与睡眠结构趋势</h3>
        <el-radio-group :model-value="days" size="small" @update:model-value="handleDaysChange">
          <el-radio-button :value="7">近 7 天</el-radio-button>
          <el-radio-button :value="30">近 30 天</el-radio-button>
        </el-radio-group>
      </div>
      <div ref="historyChartRef" class="h-64 w-full" />
    </div>
  </section>
</template>
