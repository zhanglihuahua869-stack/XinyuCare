<script setup lang="ts">
import { ElMessage } from "element-plus";
import { computed, ref, watch } from "vue";
import { chatScaleTurnApi, submitScaleApi } from "@/api/assessment";
import type { ScaleCode, ScaleRecordResult, ScaleTemplate } from "@/types/assessment";

const props = defineProps<{
  templates: ScaleTemplate[];
}>();

const emit = defineEmits<{
  (e: "completed", record: ScaleRecordResult): void;
}>();

const activeCode = ref<ScaleCode>("PHQ-9");
const answers = ref<number[]>(Array(9).fill(-1));
const chatInput = ref<string>("");
const chatReply = ref<string>("你可以用自己的话描述近两周感受，AI 助手会帮你匹配选项分值；也可直接点选作答。");
const currentStep = ref<number>(0);
const submitting = ref<boolean>(false);
const guiding = ref<boolean>(false);
const savedRecord = ref<ScaleRecordResult | null>(null);

const currentTemplate = computed<ScaleTemplate | undefined>(() =>
  props.templates.find((t) => t.code === activeCode.value)
);

watch(activeCode, (code) => {
  const len = code === "PHQ-9" ? 9 : 7;
  answers.value = Array(len).fill(-1);
  currentStep.value = 0;
  savedRecord.value = null;
});

const allAnswered = computed<boolean>(() => answers.value.every((v) => v >= 0));

const handleAiGuide = async (): Promise<void> => {
  if (!chatInput.value.trim()) {
    ElMessage.warning("请先输入你的感受描述");
    return;
  }
  guiding.value = true;
  try {
    const res = await chatScaleTurnApi(activeCode.value, currentStep.value, chatInput.value);
    chatReply.value = res.reply;
    if (res.suggested_score !== null && currentStep.value < answers.value.length) {
      answers.value[currentStep.value] = res.suggested_score;
    }
    currentStep.value = res.next_step;
    chatInput.value = "";
  } finally {
    guiding.value = false;
  }
};

const handleSubmit = async (): Promise<void> => {
  if (!allAnswered.value) {
    ElMessage.warning("请完成所有量表题目后再提交");
    return;
  }
  submitting.value = true;
  try {
    const rec = await submitScaleApi(activeCode.value, answers.value);
    savedRecord.value = rec;
    emit("completed", rec);
    ElMessage.success("量表评估已完成");
  } finally {
    submitting.value = false;
  }
};
</script>

<template>
  <div class="space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <el-radio-group v-model="activeCode" size="small">
        <el-radio-button value="PHQ-9">PHQ-9 抑郁筛查</el-radio-button>
        <el-radio-button value="GAD-7">GAD-7 焦虑筛查</el-radio-button>
      </el-radio-group>
      <span class="text-xs text-slate-400">客观计分由确定性规则计算</span>
    </div>

    <div class="rounded-xl border border-indigo-100 bg-indigo-50/60 p-3.5 text-xs space-y-2">
      <div class="font-medium text-indigo-900">AI 对话式填答助手（第 {{ currentStep + 1 }} 题）：</div>
      <p class="text-indigo-800 leading-relaxed">{{ chatReply }}</p>
      <div class="flex gap-2">
        <el-input v-model="chatInput" size="small" placeholder="例如：最近经常睡不好、提不起劲..." @keyup.enter="handleAiGuide" />
        <el-button size="small" type="primary" :loading="guiding" @click="handleAiGuide">AI 引导填分</el-button>
      </div>
    </div>

    <div v-if="currentTemplate" class="space-y-3 max-h-96 overflow-y-auto pr-1">
      <div
        v-for="q in currentTemplate.questions"
        :key="q.index"
        class="rounded-xl border p-3 transition"
        :class="currentStep === q.index ? 'border-indigo-300 bg-indigo-50/20' : 'border-slate-200 bg-white'"
        @click="currentStep = q.index"
      >
        <p class="text-sm font-medium text-slate-800 mb-2">{{ q.index + 1 }}. {{ q.question }}</p>
        <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <button
            v-for="opt in q.options"
            :key="opt.score"
            type="button"
            class="rounded-lg border px-2.5 py-1.5 text-xs transition"
            :class="
              answers[q.index] === opt.score
                ? 'border-indigo-600 bg-indigo-600 text-white'
                : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
            "
            @click="answers[q.index] = opt.score"
          >
            {{ opt.label }} ({{ opt.score }})
          </button>
        </div>
      </div>
    </div>

    <div class="flex items-center justify-between pt-2">
      <span class="text-xs text-slate-500">
        已完成 {{ answers.filter((v) => v >= 0).length }} / {{ answers.length }} 题
      </span>
      <el-button type="primary" :loading="submitting" :disabled="!allAnswered" @click="handleSubmit">
        提交量表并计算得分
      </el-button>
    </div>

    <div v-if="savedRecord" class="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs space-y-1">
      <div class="flex items-center justify-between font-semibold text-emerald-900">
        <span>{{ savedRecord.scale_name }}：{{ savedRecord.total_score }} / {{ savedRecord.max_score }} 分</span>
        <el-tag size="small" type="success">{{ savedRecord.severity_level }}</el-tag>
      </div>
      <p class="text-emerald-800">{{ savedRecord.interpretation }}</p>
    </div>
  </div>
</template>
