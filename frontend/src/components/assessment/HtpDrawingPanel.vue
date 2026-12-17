<script setup lang="ts">
import { Delete, MagicStick, Upload } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";
import { analyzeHtpApi } from "@/api/assessment";
import type { ModalityAnalysisResult } from "@/types/assessment";

const emit = defineEmits<{
  (e: "completed", result: ModalityAnalysisResult): void;
}>();

const canvasRef = ref<HTMLCanvasElement | null>(null);
const fileInputRef = ref<HTMLInputElement | null>(null);
const penColor = ref<string>("#1e293b");
const isDrawing = ref<boolean>(false);
const hasDrawn = ref<boolean>(false);
const analyzing = ref<boolean>(false);
const analysisResult = ref<ModalityAnalysisResult | null>(null);

const resetCanvasBackground = (): void => {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  hasDrawn.value = false;
};

const getPoint = (event: PointerEvent): { x: number; y: number } => {
  const canvas = canvasRef.value!;
  const rect = canvas.getBoundingClientRect();
  return {
    x: ((event.clientX - rect.left) / rect.width) * canvas.width,
    y: ((event.clientY - rect.top) / rect.height) * canvas.height,
  };
};

const handlePointerDown = (event: PointerEvent): void => {
  const ctx = canvasRef.value?.getContext("2d");
  if (!ctx) return;
  const { x, y } = getPoint(event);
  ctx.strokeStyle = penColor.value;
  ctx.lineWidth = 3;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(x, y);
  isDrawing.value = true;
  hasDrawn.value = true;
};

const handlePointerMove = (event: PointerEvent): void => {
  if (!isDrawing.value) return;
  const ctx = canvasRef.value?.getContext("2d");
  if (!ctx) return;
  const { x, y } = getPoint(event);
  ctx.lineTo(x, y);
  ctx.stroke();
};

const handlePointerUp = (): void => {
  isDrawing.value = false;
};

const submitBlob = async (blob: Blob, filename: string): Promise<void> => {
  analyzing.value = true;
  try {
    const res = await analyzeHtpApi(blob, filename);
    analysisResult.value = res;
    emit("completed", res);
    ElMessage.success("HTP 绘画投射解析完成");
  } finally {
    analyzing.value = false;
  }
};

const handleSubmitCanvas = (): void => {
  if (!hasDrawn.value || !canvasRef.value) {
    ElMessage.warning("请先在画板上简单画出“房子、树与人”，或直接上传手绘照片");
    return;
  }
  canvasRef.value.toBlob((blob) => {
    if (blob) void submitBlob(blob, "htp_canvas.png");
  }, "image/png");
};

const handleFileChange = (event: Event): void => {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) {
    void submitBlob(file, file.name);
  }
  input.value = "";
};

onMounted(() => {
  resetCanvasBackground();
});
</script>

<template>
  <div class="space-y-3">
    <p class="text-xs text-slate-500">
      请在下方画布自由绘制包含「房子、一棵树、一个人」的画作（支持鼠标与触屏），或直接上传纸笔画作照片。
    </p>

    <div class="flex flex-wrap items-center gap-2">
      <el-color-picker v-model="penColor" size="small" />
      <el-button size="small" :icon="Delete" plain @click="resetCanvasBackground">清空画板</el-button>
      <el-button size="small" :icon="Upload" plain @click="fileInputRef?.click()">上传手绘照片</el-button>
      <el-button size="small" type="primary" :icon="MagicStick" :loading="analyzing" @click="handleSubmitCanvas">
        提交画作 AI 分析
      </el-button>
      <input ref="fileInputRef" type="file" accept="image/png,image/jpeg,image/webp" class="hidden" @change="handleFileChange" />
    </div>

    <canvas
      ref="canvasRef"
      width="640"
      height="320"
      class="w-full touch-none rounded-xl border border-slate-300 bg-white cursor-crosshair"
      @pointerdown="handlePointerDown"
      @pointermove="handlePointerMove"
      @pointerup="handlePointerUp"
      @pointerleave="handlePointerUp"
    />

    <div v-if="analysisResult" v-loading="analyzing" class="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs space-y-2">
      <div class="flex items-center justify-between">
        <span class="font-bold text-slate-900 text-sm">投射主题：{{ analysisResult.emotion_label }}</span>
        <el-tag size="small">稳定度 {{ analysisResult.valence_score }}/100</el-tag>
      </div>
      <p class="text-slate-600 leading-relaxed">{{ analysisResult.summary }}</p>
      <div class="flex flex-wrap gap-1.5">
        <el-tag v-for="clue in analysisResult.stress_clues" :key="clue" size="small" type="info" effect="plain">
          {{ clue }}
        </el-tag>
      </div>
    </div>
  </div>
</template>
