<script setup lang="ts">
import { Connection, Cpu, Refresh } from "@element-plus/icons-vue";
import type { ScenarioCode, ScenarioOption } from "@/types/wearable";

defineProps<{
  scenarios: ScenarioOption[];
  activeScenario: ScenarioCode;
  deviceName: string;
  isLiveRunning: boolean;
  switching: boolean;
}>();

const emit = defineEmits<{
  (e: "switch-scenario", scenario: ScenarioCode): void;
  (e: "toggle-stream"): void;
  (e: "open-ai-status"): void;
}>();
</script>

<template>
  <section class="rounded-2xl bg-gradient-to-r from-indigo-600 via-blue-600 to-cyan-600 p-5 text-white shadow-lg">
    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div class="flex items-start gap-3">
        <div class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-white/20 backdrop-blur">
          <el-icon :size="24"><Connection /></el-icon>
        </div>
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="text-lg font-bold">{{ deviceName || "SimBand Pro 虚拟演示手环" }}</h2>
            <span class="inline-flex items-center gap-1.5 rounded-full bg-amber-400/25 px-2.5 py-0.5 text-xs font-medium text-amber-100 border border-amber-300/40">
              模拟演示模式 (is_mock = true)
            </span>
            <span class="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-xs font-medium text-emerald-100">
              <span class="h-2 w-2 rounded-full" :class="isLiveRunning ? 'bg-emerald-300 animate-pulse' : 'bg-slate-300'" />
              {{ isLiveRunning ? "实时采集中 (2.5s/帧)" : "已暂停" }}
            </span>
          </div>
          <p class="mt-1 text-xs text-white/80">
            一期通过后端平滑生理模型生成演示波形，底部已预留真实多厂商设备数据源适配结构
          </p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <el-button size="small" :icon="Refresh" @click="emit('toggle-stream')">
          {{ isLiveRunning ? "暂停波形" : "恢复波形" }}
        </el-button>
        <el-button size="small" :icon="Cpu" plain class="!bg-white/15 !text-white !border-white/30 hover:!bg-white/25" @click="emit('open-ai-status')">
          AI 槽位状态
        </el-button>
      </div>
    </div>

    <div class="mt-4 border-t border-white/20 pt-4">
      <p class="mb-2 text-xs font-medium text-white/85">切换演示剧本（观察生理曲线与 AI 评估同步变化）：</p>
      <div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
        <button
          v-for="item in scenarios"
          :key="item.code"
          type="button"
          :disabled="switching"
          class="rounded-xl p-3 text-left transition border"
          :class="
            activeScenario === item.code
              ? 'bg-white text-slate-900 border-white shadow'
              : 'bg-white/10 text-white border-white/20 hover:bg-white/20'
          "
          @click="emit('switch-scenario', item.code)"
        >
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold">{{ item.name }}</span>
            <el-tag size="small" :type="item.tag_type" effect="light">
              {{ activeScenario === item.code ? "当前激活" : "切换" }}
            </el-tag>
          </div>
          <p class="mt-1 text-xs opacity-80 line-clamp-2">{{ item.description }}</p>
        </button>
      </div>
    </div>
  </section>
</template>
