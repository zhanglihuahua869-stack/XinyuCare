<script setup lang="ts">
import { ref, watch } from "vue";
import { useECharts } from "@/composables/useECharts";
import type { AssessmentResult, RiskLevel } from "@/types/assessment";

const props = defineProps<{
  report: AssessmentResult | null;
}>();

const radarChartRef = ref<HTMLElement | null>(null);
const { setOption } = useECharts(radarChartRef);

const riskTag = (level: RiskLevel) => {
  if (level === "high") return { text: "重点关注信号", type: "danger" as const };
  if (level === "moderate") return { text: "轻中度负荷", type: "warning" as const };
  return { text: "整体状态平稳", type: "success" as const };
};

watch(
  () => props.report,
  (val) => {
    if (!val) return;
    setOption({
      tooltip: {},
      radar: {
        indicator: val.radar_dimensions.map((d) => ({ name: d.dimension, max: 100 })),
        radius: "64%",
      },
      series: [
        {
          type: "radar",
          data: [
            {
              value: val.radar_dimensions.map((d) => d.score),
              name: "多模态身心平衡指数",
              areaStyle: { color: "rgba(79, 70, 229, 0.2)" },
              lineStyle: { color: "#4f46e5", width: 2 },
            },
          ],
        },
      ],
    });
  },
  { immediate: true }
);
</script>

<template>
  <div v-if="report" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
    <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
      <div>
        <div class="flex flex-wrap items-center gap-2">
          <h3 class="text-lg font-bold text-slate-900">{{ report.headline }}</h3>
          <el-tag :type="riskTag(report.risk_level).type" size="small">
            {{ riskTag(report.risk_level).text }}
          </el-tag>
          <el-tag type="info" size="small" effect="plain">
            融合模态：{{ report.modalities_used.join(" + ") }}
          </el-tag>
        </div>
        <p class="mt-1.5 text-sm text-slate-600 leading-relaxed">{{ report.fusion_summary }}</p>
      </div>

      <div class="shrink-0 rounded-2xl bg-indigo-50 px-5 py-3 text-center border border-indigo-100">
        <div class="text-xs text-indigo-600">综合平衡分</div>
        <div class="text-3xl font-extrabold text-indigo-700">{{ report.overall_score }}</div>
      </div>
    </div>

    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div class="rounded-xl border border-slate-100 bg-slate-50/70 p-3">
        <div ref="radarChartRef" class="h-64 w-full" />
      </div>
      <div class="rounded-xl border border-slate-100 bg-slate-50/70 p-4 space-y-2">
        <h4 class="text-sm font-semibold text-slate-800">个性化自我关怀与干预建议</h4>
        <ul class="space-y-2 text-xs text-slate-600">
          <li v-for="(rec, idx) in report.recommendations" :key="idx" class="rounded-lg bg-white p-2.5 border border-slate-200">
            {{ idx + 1 }}. {{ rec }}
          </li>
        </ul>
      </div>
    </div>

    <div class="rounded-xl border border-blue-100 bg-blue-50/70 px-4 py-3 text-xs text-blue-800">
      {{ report.disclaimer }}
    </div>
  </div>
</template>
