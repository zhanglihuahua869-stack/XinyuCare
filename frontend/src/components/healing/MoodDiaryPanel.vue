<script setup lang="ts">
import { ElMessage, type FormInstance, type FormRules } from "element-plus";
import { onMounted, reactive, ref } from "vue";
import { createMoodDiaryApi, deleteMoodDiaryApi, getMoodDiariesApi } from "@/api/healing";
import type { MoodDiaryItem } from "@/types/healing";

const formRef = ref<FormInstance>();
const loading = ref<boolean>(false);
const saving = ref<boolean>(false);
const diaries = ref<MoodDiaryItem[]>([]);
const total = ref<number>(0);
const page = ref<number>(1);
const pageSize = 6;

const moodTags = ["平静", "放松", "疲惫", "焦虑", "低落", "感恩"];

const formModel = reactive({
  mood_tag: "平静",
  mood_score: 4,
  title: "",
  content: "",
});

const rules: FormRules = {
  title: [{ required: true, message: "请填写日记标题", trigger: "blur" }],
  content: [{ required: true, message: "请写下今天的感受或事件", trigger: "blur" }],
};

const loadDiaries = async (targetPage = page.value): Promise<void> => {
  page.value = targetPage;
  loading.value = true;
  try {
    const res = await getMoodDiariesApi(targetPage, pageSize);
    diaries.value = res.items;
    total.value = res.total;
  } finally {
    loading.value = false;
  }
};

const handleSave = async (): Promise<void> => {
  await formRef.value?.validate();
  saving.value = true;
  try {
    await createMoodDiaryApi({ ...formModel });
    formModel.title = "";
    formModel.content = "";
    ElMessage.success("情绪日记已保存");
    await loadDiaries(1);
  } finally {
    saving.value = false;
  }
};

const handleDelete = async (id: number): Promise<void> => {
  await deleteMoodDiaryApi(id);
  ElMessage.success("日记已删除");
  await loadDiaries(page.value);
};

onMounted(() => {
  void loadDiaries(1);
});
</script>

<template>
  <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
    <div class="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-5">
      <h3 class="mb-3 text-base font-bold text-slate-900">记录今日情绪日记</h3>
      <el-form ref="formRef" :model="formModel" :rules="rules" label-position="top">
        <el-form-item label="当前情绪标签">
          <div class="flex flex-wrap gap-1.5">
            <el-check-tag
              v-for="tag in moodTags"
              :key="tag"
              :checked="formModel.mood_tag === tag"
              @change="formModel.mood_tag = tag"
            >
              {{ tag }}
            </el-check-tag>
          </div>
        </el-form-item>
        <el-form-item label="情绪愉悦度 (1~5)">
          <el-rate v-model="formModel.mood_score" :max="5" />
        </el-form-item>
        <el-form-item label="标题" prop="title">
          <el-input v-model="formModel.title" placeholder="例如：午后散步后头脑清醒了很多" />
        </el-form-item>
        <el-form-item label="具体事件与内心想法" prop="content">
          <el-input
            v-model="formModel.content"
            type="textarea"
            :rows="4"
            placeholder="尝试客观写下触发事件、自动想法与自我安抚..."
          />
        </el-form-item>
        <el-button type="primary" :loading="saving" class="w-full" @click="handleSave">
          保存情绪日记
        </el-button>
      </el-form>
    </div>

    <div v-loading="loading" class="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
      <div class="flex items-center justify-between">
        <h3 class="text-base font-bold text-slate-900">我的情绪日记时间轴</h3>
        <span class="text-xs text-slate-400">仅本人可见</span>
      </div>

      <el-empty v-if="diaries.length === 0" description="还没有记录，试着写下第一篇情绪日记吧" :image-size="64" />
      <div v-else class="space-y-3">
        <div v-for="item in diaries" :key="item.id" class="rounded-xl border border-slate-200 p-3.5 text-xs space-y-1.5">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-2">
              <span class="text-sm font-semibold text-slate-900">{{ item.title }}</span>
              <el-tag size="small" type="info">{{ item.mood_tag }}</el-tag>
              <span class="text-amber-500">★ {{ item.mood_score }}/5</span>
            </div>
            <el-popconfirm title="确认删除这篇日记吗？" @confirm="handleDelete(item.id)">
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </div>
          <p class="text-slate-600 whitespace-pre-line leading-relaxed">{{ item.content }}</p>
        </div>
      </div>

      <div class="flex justify-end pt-2">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          @current-change="loadDiaries"
        />
      </div>
    </div>
  </div>
</template>
