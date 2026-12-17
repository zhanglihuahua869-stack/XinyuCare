<script setup lang="ts">
import { computed } from "vue";
import type { WearableRealtimePoint } from "@/types/wearable";

const props = defineProps<{
  realtime: WearableRealtimePoint | null;
  loading: boolean;
}>();

interface MetricCard {
  key: string;
  label: string;
  value: string;
  unit: string;
  accent: string;
  hint: string;
}

const cards = computed<MetricCard[]>(() => {
  const pt = props.realtime;
  return [
    {
      key: "hr",
      label: "实时心率",
      value: pt ? `${pt.heart_rate}` : "--",
      unit: "bpm",
      accent: "border-rose-200 bg-rose-50/70 text-rose-700",
      hint: "反映交感神经活跃度",
    },
    {
      key: "spo2",
      label: "血氧饱和度",
      value: pt ? `${pt.blood_oxygen}` : "--",
      unit: "%",
      accent: "border-sky-200 bg-sky-50/70 text-sky-700",
      hint: "基础呼吸供氧状态",
    },
    {
      key: "stress",
      label: "压力指数 (HRV)",
      value: pt ? `${pt.stress_level}` : "--",
      unit: "/100",
      accent: "border-amber-200 bg-amber-50/70 text-amber-700",
      hint: "心率变异性压力推算",
    },
    {
      key: "temp",
      label: "体表温度",
      value: pt ? `${pt.temperature.toFixed(1)}` : "--",
      unit: "°C",
      accent: "border-orange-200 bg-orange-50/70 text-orange-700",
      hint: "应激与节律辅助参考",
    },
    {
      key: "sleep",
      label: "夜间睡眠",
      value: pt ? `${pt.sleep_hours.toFixed(1)}` : "--",
      unit: `h (深睡 ${pt ? pt.deep_sleep_hours.toFixed(1) : "--"}h)`,
      accent: "border-indigo-200 bg-indigo-50/70 text-indigo-700",
      hint: "抑郁/焦虑强关联指标",
    },
    {
      key: "steps",
      label: "今日步数",
      value: pt ? `${pt.steps}` : "--",
      unit: `步 / ${pt?.calories ?? 0} kcal`,
      accent: "border-emerald-200 bg-emerald-50/70 text-emerald-700",
      hint: "躯体活力与运动量",
    },
  ];
});
</script>

<template>
  <section>
    <div v-if="realtime && realtime.warning_flags.length > 0" class="mb-3 flex flex-wrap items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
      <span class="font-semibold">体征波动提示：</span>
      <el-tag v-for="flag in realtime.warning_flags" :key="flag" type="warning" size="small" effect="plain">
        {{ flag }}
      </el-tag>
      <span class="text-amber-600 ml-auto">注：模拟信号提示，非临床诊断</span>
    </div>

    <div v-loading="loading" class="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
      <div
        v-for="card in cards"
        :key="card.key"
        class="rounded-2xl border p-4 shadow-sm transition hover:shadow-md"
        :class="card.accent"
      >
        <p class="text-xs font-medium opacity-80">{{ card.label }}</p>
        <div class="mt-2 flex items-baseline gap-1">
          <span class="text-2xl font-bold tracking-tight text-slate-900">{{ card.value }}</span>
          <span class="text-xs text-slate-500">{{ card.unit }}</span>
        </div>
        <p class="mt-1.5 text-[11px] text-slate-500">{{ card.hint }}</p>
      </div>
    </div>
  </section>
</template>
