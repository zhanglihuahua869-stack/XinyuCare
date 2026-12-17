<script setup lang="ts">
import { MagicStick } from "@element-plus/icons-vue";
import type { WearableAiReport } from "@/types/wearable";

defineProps<{
  report: WearableAiReport | null;
  evaluating: boolean;
}>();

const emit = defineEmits<{
  (e: "run-evaluate"): void;
}>();

const riskBadge = (level: "low" | "moderate" | "high") => {
  if (level === "high") return { text: "需重点关注", type: "danger" as const };
  if (level === "moderate") return { text: "轻中度负荷", type: "warning" as const };
  return { text: "状态平稳", type: "success" as const };
};

const dimTagType = (status: "good" | "attention" | "warning") => {
  if (status === "warning") return "danger" as const;
  if (status === "attention") return "warning" as const;
  return "success" as const;
};
</script>

<template>
  <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h3 class="text-base font-bold text-slate-900">AI 生理健康联合评估报告</h3>
        <p class="text-xs text-slate-500">结合近 7 天手环趋势与个人静息基线生成（支持真实 OpenAI 兼容模型与 Mock 降级）</p>
      </div>
      <el-button type="primary" :icon="MagicStick" :loading="evaluating" @click="emit('run-evaluate')">
        {{ report ? "重新生成 AI 评估" : "生成 AI 健康评估" }}
      </el-button>
    </div>

    <div v-if="report" class="mt-5 space-y-4">
      <div class="flex flex-col gap-4 rounded-2xl bg-slate-50 p-4 border border-slate-100 md:flex-row md:items-center md:justify-between">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <span class="text-lg font-bold text-slate-900">{{ report.headline }}</span>
            <el-tag :type="riskBadge(report.risk_level).type" size="small">
              {{ riskBadge(report.risk_level).text }}
            </el-tag>
            <el-tag type="info" size="small" effect="plain">
              模型: {{ report.model_used }}
            </el-tag>
          </div>
          <p class="mt-2 text-sm leading-relaxed text-slate-600">{{ report.summary }}</p>
        </div>
        <div class="shrink-0 text-center rounded-xl bg-white px-5 py-3 border border-slate-200">
          <div class="text-xs text-slate-400">综合生理分</div>
          <div class="text-3xl font-extrabold text-indigo-600">{{ report.overall_score }}</div>
        </div>
      </div>

      <div class="grid grid-cols-1 gap-3 md:grid-cols-2">
        <div v-for="dim in report.dimensions" :key="dim.category" class="rounded-xl border border-slate-200 p-4">
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold text-slate-800">{{ dim.category }}</span>
            <el-tag :type="dimTagType(dim.status)" size="small">{{ dim.score }} 分</el-tag>
          </div>
          <p class="mt-2 text-xs leading-relaxed text-slate-600">{{ dim.summary }}</p>
          <ul class="mt-2 space-y-1 text-xs text-slate-500">
            <li v-for="rec in dim.recommendations" :key="rec">• {{ rec }}</li>
          </ul>
        </div>
      </div>

      <div class="rounded-xl border border-blue-100 bg-blue-50/70 px-4 py-3 text-xs text-blue-800">
        {{ report.disclaimer }}
      </div>
    </div>

    <el-empty v-else description="点击右上角按钮，基于当前手环模拟数据生成结构化评估报告" :image-size="72" />
  </section>
</template>
