<script setup lang="ts">
import { Camera, Upload } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { onBeforeUnmount, ref } from "vue";
import { analyzeExpressionApi } from "@/api/assessment";
import type { ModalityAnalysisResult } from "@/types/assessment";

const emit = defineEmits<{
  (e: "completed", result: ModalityAnalysisResult): void;
}>();

const fileInputRef = ref<HTMLInputElement | null>(null);
const videoRef = ref<HTMLVideoElement | null>(null);
const cameraActive = ref<boolean>(false);
const analyzing = ref<boolean>(false);
const previewUrl = ref<string>("");
const analysisResult = ref<ModalityAnalysisResult | null>(null);

let mediaStream: MediaStream | null = null;

const stopCamera = (): void => {
  mediaStream?.getTracks().forEach((track) => track.stop());
  mediaStream = null;
  cameraActive.value = false;
};

const startCamera = async (): Promise<void> => {
  if (!navigator.mediaDevices?.getUserMedia) {
    ElMessage.warning("当前浏览器不支持直接调用摄像头，请点击上传本地照片");
    return;
  }
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" } });
    cameraActive.value = true;
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream;
    }
  } catch {
    ElMessage.warning("无法打开摄像头（可能未授权或非 HTTPS），已自动保留照片上传通道");
  }
};

const runAnalyze = async (blob: Blob, filename: string): Promise<void> => {
  analyzing.value = true;
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
  previewUrl.value = URL.createObjectURL(blob);
  try {
    const res = await analyzeExpressionApi(blob, filename);
    analysisResult.value = res;
    emit("completed", res);
    ElMessage.success("面部情绪特征分析完成");
  } finally {
    analyzing.value = false;
  }
};

const capturePhoto = async (): Promise<void> => {
  if (!videoRef.value) return;
  const canvas = document.createElement("canvas");
  canvas.width = videoRef.value.videoWidth || 480;
  canvas.height = videoRef.value.videoHeight || 360;
  canvas.getContext("2d")?.drawImage(videoRef.value, 0, 0, canvas.width, canvas.height);
  stopCamera();
  canvas.toBlob((blob) => {
    if (blob) void runAnalyze(blob, "camera_expression.png");
  }, "image/png");
};

const handleFileChange = (event: Event): void => {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) {
    void runAnalyze(file, file.name);
  }
  input.value = "";
};

onBeforeUnmount(() => {
  stopCamera();
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
});
</script>

<template>
  <div class="space-y-4">
    <div class="flex flex-wrap gap-2">
      <el-button v-if="!cameraActive" :icon="Camera" @click="startCamera">开启摄像头自拍</el-button>
      <el-button v-else type="primary" :icon="Camera" @click="capturePhoto">立即抓拍分析</el-button>
      <el-button v-if="cameraActive" plain @click="stopCamera">关闭摄像头</el-button>
      <el-button :icon="Upload" plain @click="fileInputRef?.click()">上传面部照片 (PNG/JPG)</el-button>
      <input ref="fileInputRef" type="file" accept="image/png,image/jpeg,image/webp" class="hidden" @change="handleFileChange" />
    </div>

    <div v-if="cameraActive" class="overflow-hidden rounded-xl border border-slate-200 bg-black">
      <video ref="videoRef" autoplay playsinline class="mx-auto max-h-64" />
    </div>

    <div v-loading="analyzing" class="grid grid-cols-1 gap-4 md:grid-cols-2">
      <div v-if="previewUrl" class="flex items-center justify-center rounded-xl border border-slate-200 bg-slate-50 p-2">
        <img :src="previewUrl" alt="表情预览" class="max-h-52 rounded-lg object-contain" />
      </div>
      <div v-if="analysisResult" class="rounded-xl border border-slate-200 bg-white p-4 text-xs space-y-2">
        <div class="flex items-center justify-between">
          <span class="font-bold text-slate-900 text-sm">{{ analysisResult.emotion_label }}</span>
          <el-tag size="small" type="info">效价 {{ analysisResult.valence_score }}/100</el-tag>
        </div>
        <p class="text-slate-600 leading-relaxed">{{ analysisResult.summary }}</p>
        <div class="flex flex-wrap gap-1.5">
          <el-tag v-for="clue in analysisResult.stress_clues" :key="clue" size="small" effect="plain">
            {{ clue }}
          </el-tag>
        </div>
      </div>
    </div>
  </div>
</template>
