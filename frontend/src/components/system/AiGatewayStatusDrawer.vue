<script setup lang="ts">
import type { AIStatusResult } from "@/types/system";

defineProps<{
  visible: boolean;
  statusData: AIStatusResult | null;
  loading: boolean;
}>();

const emit = defineEmits<{
  (e: "update:visible", value: boolean): void;
}>();

const slotLabels: Record<string, string> = {
  chat: "对话与评估 (LLM_CHAT)",
  vision: "视觉多模态 (LLM_VISION)",
  asr: "语音识别 (ASR)",
  embedding: "知识库向量 (EMBEDDING)",
};
</script>

<template>
  <el-drawer
    :model-value="visible"
    title="AI 多槽位网关配置状态"
    size="420px"
    @update:model-value="(val: boolean) => emit('update:visible', val)"
  >
    <div v-loading="loading" class="space-y-4">
      <div v-if="statusData" class="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 space-y-1">
        <div>
          当前运行模式：
          <el-tag size="small" :type="statusData.mock_mode ? 'warning' : 'success'">
            {{ statusData.mock_mode ? "AI_MOCK_MODE = true（仿真降级）" : "真实外部接口模式" }}
          </el-tag>
        </div>
        <div>请求超时上限：{{ statusData.timeout_seconds }} 秒</div>
        <p class="text-slate-400">在根目录 .env 填入任意 OpenAI 协议/中转站 Key 并设为 false 即可启用真模型。</p>
      </div>

      <div v-for="slot in statusData?.slots ?? []" :key="slot.slot" class="rounded-xl border border-slate-200 p-3.5 text-xs space-y-1.5">
        <div class="flex items-center justify-between">
          <span class="font-semibold text-slate-800">{{ slotLabels[slot.slot] ?? slot.slot }}</span>
          <el-tag size="small" :type="slot.is_configured ? 'success' : 'info'">
            {{ slot.is_configured ? "已配置 Key" : "未填 Key" }}
          </el-tag>
        </div>
        <div class="text-slate-500 break-all">Base URL: {{ slot.base_url }}</div>
        <div class="text-slate-500">Model: {{ slot.model }}</div>
        <div v-if="slot.api_key_masked" class="text-slate-400">Key: {{ slot.api_key_masked }}</div>
      </div>
    </div>
  </el-drawer>
</template>
