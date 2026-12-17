<script setup lang="ts">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";
import { getHealingContentsApi, getHealingLogsApi, submitHealingLogApi } from "@/api/healing";
import BreathingGuideWidget from "@/components/healing/BreathingGuideWidget.vue";
import type { HealingContentItem, HealingLogItem } from "@/types/healing";

const contents = ref<HealingContentItem[]>([]);
const logs = ref<HealingLogItem[]>([]);
const activeContent = ref<HealingContentItem | null>(null);
const loading = ref<boolean>(false);
const submitting = ref<boolean>(false);
const moodAfter = ref<number>(4);
const note = ref<string>("");

const loadData = async (): Promise<void> => {
  loading.value = true;
  try {
    const [cList, lList] = await Promise.all([getHealingContentsApi(), getHealingLogsApi()]);
    contents.value = cList;
    logs.value = lList;
    if (!activeContent.value && cList.length > 0) {
      activeContent.value = cList[0];
    }
  } finally {
    loading.value = false;
  }
};

const handleCheckIn = async (): Promise<void> => {
  if (!activeContent.value) return;
  submitting.value = true;
  try {
    await submitHealingLogApi({
      content_id: activeContent.value.id,
      duration_minutes: activeContent.value.duration_minutes,
      mood_after_score: moodAfter.value,
      note: note.value.trim() || undefined,
    });
    note.value = "";
    ElMessage.success("练习已记录，继续保持自我关怀");
    logs.value = await getHealingLogsApi();
  } finally {
    submitting.value = false;
  }
};

onMounted(() => {
  void loadData();
});
</script>

<template>
  <div v-loading="loading" class="space-y-5">
    <div class="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <BreathingGuideWidget />

      <div class="rounded-2xl border border-slate-200 bg-white p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">正念冥想与认知引导课程</h3>
          <span class="text-xs text-slate-400">已结合体征与评估自动置顶推荐</span>
        </div>

        <div class="space-y-2.5 max-h-60 overflow-y-auto pr-1">
          <button
            v-for="item in contents"
            :key="item.id"
            type="button"
            class="w-full rounded-xl border p-3 text-left transition"
            :class="
              activeContent?.id === item.id
                ? 'border-indigo-500 bg-indigo-50/50'
                : 'border-slate-200 hover:bg-slate-50'
            "
            @click="activeContent = item"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-sm font-semibold text-slate-900">{{ item.title }}</span>
              <div class="flex items-center gap-1.5">
                <el-tag v-if="item.is_recommended" type="success" size="small">智能推荐</el-tag>
                <el-tag size="small" type="info" effect="plain">{{ item.duration_minutes }} 分钟</el-tag>
              </div>
            </div>
            <p class="mt-1 text-xs text-slate-500">{{ item.description }}</p>
          </button>
        </div>

        <div v-if="activeContent" class="rounded-xl bg-slate-50 p-3.5 text-xs space-y-2 border border-slate-200">
          <div class="font-semibold text-slate-800">练习步骤：</div>
          <p class="text-slate-600 leading-relaxed">{{ activeContent.guide_steps }}</p>
          <div class="flex flex-wrap items-center gap-3 pt-1">
            <span>练后愉悦度：</span>
            <el-rate v-model="moodAfter" :max="5" />
          </div>
          <div class="flex gap-2 pt-1">
            <el-input v-model="note" size="small" placeholder="写一句练习后感受（选填）" />
            <el-button size="small" type="primary" :loading="submitting" @click="handleCheckIn">
              完成打卡
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <div class="rounded-2xl border border-slate-200 bg-white p-4">
      <h4 class="mb-2 text-sm font-semibold text-slate-800">近期疗愈练习打卡 ({{ logs.length }})</h4>
      <el-table :data="logs" size="small" stripe>
        <el-table-column prop="content_title" label="课程名称" min-width="180" />
        <el-table-column prop="duration_minutes" label="时长(分)" width="90" />
        <el-table-column prop="mood_after_score" label="练后评分" width="90" />
        <el-table-column prop="note" label="感受备注" min-width="180" />
      </el-table>
    </div>
  </div>
</template>
