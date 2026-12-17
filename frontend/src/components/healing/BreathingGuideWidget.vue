<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";

type PatternKey = "478" | "box";

interface PhaseStep {
  label: string;
  seconds: number;
  scaleClass: string;
}

const PATTERNS: Record<PatternKey, { title: string; steps: PhaseStep[] }> = {
  "478": {
    title: "4-7-8 助眠减压呼吸",
    steps: [
      { label: "缓慢吸气", seconds: 4, scaleClass: "scale-125 bg-indigo-500" },
      { label: "屏息保持", seconds: 7, scaleClass: "scale-125 bg-violet-500" },
      { label: "匀速呼气", seconds: 8, scaleClass: "scale-90 bg-teal-500" },
    ],
  },
  box: {
    title: "4-4-4-4 盒式专注呼吸",
    steps: [
      { label: "吸气", seconds: 4, scaleClass: "scale-125 bg-indigo-500" },
      { label: "屏息", seconds: 4, scaleClass: "scale-125 bg-blue-500" },
      { label: "呼气", seconds: 4, scaleClass: "scale-90 bg-teal-500" },
      { label: "放松等待", seconds: 4, scaleClass: "scale-90 bg-slate-400" },
    ],
  },
};

const activePattern = ref<PatternKey>("478");
const running = ref<boolean>(false);
const stepIndex = ref<number>(0);
const remainSec = ref<number>(4);
const rounds = ref<number>(0);

let timer: number | null = null;

const currentStep = computed<PhaseStep>(() => PATTERNS[activePattern.value].steps[stepIndex.value]);

const stopGuide = (): void => {
  if (timer !== null) {
    window.clearInterval(timer);
    timer = null;
  }
  running.value = false;
  stepIndex.value = 0;
  remainSec.value = PATTERNS[activePattern.value].steps[0].seconds;
};

const startGuide = (): void => {
  stopGuide();
  running.value = true;
  timer = window.setInterval(() => {
    if (remainSec.value > 1) {
      remainSec.value -= 1;
      return;
    }
    const steps = PATTERNS[activePattern.value].steps;
    const nextIdx = (stepIndex.value + 1) % steps.length;
    if (nextIdx === 0) rounds.value += 1;
    stepIndex.value = nextIdx;
    remainSec.value = steps[nextIdx].seconds;
  }, 1000);
};

const handlePatternChange = (pattern: PatternKey): void => {
  activePattern.value = pattern;
  rounds.value = 0;
  stopGuide();
};

const onPatternSelect = (value: string | number | boolean | undefined): void => {
  handlePatternChange(String(value) as PatternKey);
};

onBeforeUnmount(() => {
  stopGuide();
});
</script>

<template>
  <div class="rounded-2xl border border-slate-200 bg-gradient-to-br from-indigo-50 via-white to-teal-50 p-5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h3 class="text-base font-bold text-slate-900">呼吸引导练习器</h3>
        <p class="text-xs text-slate-500">通过延长呼气激活迷走神经，帮助心率平滑回落</p>
      </div>
      <el-radio-group :model-value="activePattern" size="small" @update:model-value="onPatternSelect">
        <el-radio-button value="478">4-7-8 助眠</el-radio-button>
        <el-radio-button value="box">4-4-4-4 盒式</el-radio-button>
      </el-radio-group>
    </div>

    <div class="my-8 flex flex-col items-center justify-center">
      <div
        class="flex h-40 w-40 items-center justify-center rounded-full text-white shadow-lg transition-all duration-1000"
        :class="running ? currentStep.scaleClass : 'scale-100 bg-indigo-500/80'"
      >
        <div class="text-center">
          <div class="text-lg font-bold">{{ running ? currentStep.label : "准备开始" }}</div>
          <div class="mt-1 text-2xl font-extrabold">{{ running ? `${remainSec}s` : "点击启动" }}</div>
        </div>
      </div>
      <div class="mt-6 flex items-center gap-3">
        <el-button v-if="!running" type="primary" @click="startGuide">开始引导</el-button>
        <el-button v-else type="warning" plain @click="stopGuide">结束练习</el-button>
        <span class="text-xs text-slate-500">已完成 {{ rounds }} 轮呼吸循环</span>
      </div>
    </div>
  </div>
</template>
