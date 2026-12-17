<script setup lang="ts">
import { Microphone, Upload, VideoPause } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { onBeforeUnmount, ref } from "vue";
import { analyzeVoiceApi } from "@/api/assessment";
import type { ModalityAnalysisResult } from "@/types/assessment";

const emit = defineEmits<{
  (e: "completed", result: ModalityAnalysisResult): void;
}>();

const fileInputRef = ref<HTMLInputElement | null>(null);
const isRecording = ref<boolean>(false);
const analyzing = ref<boolean>(false);
const analysisResult = ref<ModalityAnalysisResult | null>(null);

let recorder: MediaRecorder | null = null;
let audioChunks: Blob[] = [];

const submitAudio = async (blob: Blob, filename: string): Promise<void> => {
  analyzing.value = true;
  try {
    const res = await analyzeVoiceApi(blob, filename);
    analysisResult.value = res;
    emit("completed", res);
    ElMessage.success("语音情绪识别完成");
  } finally {
    analyzing.value = false;
  }
};

const startRecording = async (): Promise<void> => {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    ElMessage.warning("当前环境不支持直接录音，请使用上传音频文件按钮");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (ev) => {
      if (ev.data.size > 0) audioChunks.push(ev.data);
    };
    recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(audioChunks, { type: "audio/webm" });
      void submitAudio(blob, "mic_recording.webm");
    };
    recorder.start();
    isRecording.value = true;
  } catch {
    ElMessage.warning("未取得麦克风权限，你可直接上传本地音频文件 (WAV/MP3/M4A)");
  }
};

const stopRecording = (): void => {
  if (recorder && recorder.state !== "inactive") {
    recorder.stop();
  }
  isRecording.value = false;
};

const handleFileChange = (event: Event): void => {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) {
    void submitAudio(file, file.name);
  }
  input.value = "";
};

onBeforeUnmount(() => {
  stopRecording();
});
</script>

<template>
  <div class="space-y-4">
    <p class="text-xs text-slate-500">
      用 10~30 秒讲述你最近的生活节奏、睡眠或困扰，系统将执行语音转写并评估语意情绪倾向。
    </p>

    <div class="flex flex-wrap gap-2">
      <el-button v-if="!isRecording" type="primary" :icon="Microphone" :loading="analyzing" @click="startRecording">
        开始录音倾诉
      </el-button>
      <el-button v-else type="danger" :icon="VideoPause" @click="stopRecording">
        结束并提交分析
      </el-button>
      <el-button :icon="Upload" plain :disabled="analyzing" @click="fileInputRef?.click()">
        上传音频文件 (WAV/MP3/M4A)
      </el-button>
      <input ref="fileInputRef" type="file" accept=".wav,.mp3,.webm,.m4a,audio/*" class="hidden" @change="handleFileChange" />
    </div>

    <div v-if="isRecording" class="flex items-center gap-2 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
      <span class="h-2.5 w-2.5 rounded-full bg-rose-500 animate-ping" />
      <span>正在录制您的声音，说完请点击“结束并提交分析”...</span>
    </div>

    <div v-if="analysisResult" v-loading="analyzing" class="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs space-y-2">
      <div class="flex items-center justify-between">
        <span class="font-bold text-slate-900 text-sm">语意情绪：{{ analysisResult.emotion_label }}</span>
        <el-tag size="small">松弛度 {{ analysisResult.valence_score }}/100</el-tag>
      </div>
      <div v-if="analysisResult.transcript" class="rounded-lg bg-white p-2.5 text-slate-700 border border-slate-200">
        转写文本：“{{ analysisResult.transcript }}”
      </div>
      <p class="text-slate-600 leading-relaxed">{{ analysisResult.summary }}</p>
    </div>
  </div>
</template>
