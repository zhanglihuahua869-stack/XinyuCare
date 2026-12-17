<script setup lang="ts">
import DOMPurify from "dompurify";
import { ElMessage } from "element-plus";
import { onMounted, reactive, ref } from "vue";
import {
  addCommunityCommentApi,
  createCommunityPostApi,
  deleteCommunityPostApi,
  getCommunityPostsApi,
  likeCommunityPostApi,
} from "@/api/healing";
import type { CommunityPostItem } from "@/types/healing";

const loading = ref<boolean>(false);
const posting = ref<boolean>(false);
const posts = ref<CommunityPostItem[]>([]);
const total = ref<number>(0);
const page = ref<number>(1);
const pageSize = 6;
const commentDrafts = reactive<Record<number, string>>({});
const newPost = reactive({ topic_tag: "情绪倾诉", content: "" });

const sanitizeText = (raw: string): string =>
  DOMPurify.sanitize(raw, { ALLOWED_TAGS: [], ALLOWED_ATTR: [] });

const loadPosts = async (targetPage = page.value): Promise<void> => {
  page.value = targetPage;
  loading.value = true;
  try {
    const res = await getCommunityPostsApi(targetPage, pageSize);
    posts.value = res.items;
    total.value = res.total;
  } finally {
    loading.value = false;
  }
};

const handlePublish = async (): Promise<void> => {
  if (newPost.content.trim().length < 2) {
    ElMessage.warning("请至少输入 2 个字");
    return;
  }
  posting.value = true;
  try {
    const created = await createCommunityPostApi({
      topic_tag: newPost.topic_tag,
      content: sanitizeText(newPost.content),
    });
    newPost.content = "";
    if (created.has_crisis_hint && created.crisis_support_banner) {
      ElMessage.warning({ message: created.crisis_support_banner, duration: 8000 });
    } else {
      ElMessage.success("已匿名发布到树洞社区");
    }
    await loadPosts(1);
  } finally {
    posting.value = false;
  }
};

const handleLike = async (post: CommunityPostItem): Promise<void> => {
  post.likes_count = await likeCommunityPostApi(post.id);
};

const handleReply = async (post: CommunityPostItem): Promise<void> => {
  const text = (commentDrafts[post.id] ?? "").trim();
  if (!text) return;
  const created = await addCommunityCommentApi(post.id, sanitizeText(text));
  post.comments.push(created);
  commentDrafts[post.id] = "";
};

const handleDelete = async (postId: number): Promise<void> => {
  await deleteCommunityPostApi(postId);
  ElMessage.success("已删除");
  await loadPosts(page.value);
};

onMounted(() => {
  void loadPosts(1);
});
</script>

<template>
  <div class="space-y-4">
    <div class="rounded-2xl border border-slate-200 bg-white p-4 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="text-base font-bold text-slate-900">匿名树洞互助社区</h3>
        <el-select v-model="newPost.topic_tag" size="small" class="w-36">
          <el-option label="情绪倾诉" value="情绪倾诉" />
          <el-option label="职场减压" value="职场减压" />
          <el-option label="互相打气" value="互相打气" />
          <el-option label="睡眠打卡" value="睡眠打卡" />
        </el-select>
      </div>
      <el-input
        v-model="newPost.content"
        type="textarea"
        :rows="3"
        placeholder="系统会自动分配匿名代号，欢迎安全地倾诉情绪或给伙伴送去温暖..."
      />
      <div class="flex justify-end">
        <el-button type="primary" :loading="posting" @click="handlePublish">匿名发布</el-button>
      </div>
    </div>

    <div v-loading="loading" class="space-y-3">
      <div v-for="post in posts" :key="post.id" class="rounded-2xl border border-slate-200 bg-white p-4 text-xs space-y-2.5">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="font-semibold text-indigo-700">{{ post.anonymous_alias }}</span>
            <el-tag size="small" type="info" effect="plain">{{ post.topic_tag }}</el-tag>
          </div>
          <el-popconfirm v-if="post.is_owner" title="确认删除这条树洞动态吗？" @confirm="handleDelete(post.id)">
            <template #reference>
              <el-button link type="danger" size="small">删除</el-button>
            </template>
          </el-popconfirm>
        </div>

        <p class="text-sm text-slate-700 leading-relaxed">{{ sanitizeText(post.content) }}</p>

        <div v-if="post.has_crisis_hint && post.crisis_support_banner" class="rounded-xl border border-rose-200 bg-rose-50 p-3 text-rose-800">
          {{ post.crisis_support_banner }}
        </div>

        <div class="flex items-center gap-4 pt-1">
          <el-button size="small" plain @click="handleLike(post)">
            抱抱支持 ({{ post.likes_count }})
          </el-button>
          <span class="text-slate-400">评论 {{ post.comments.length }}</span>
        </div>

        <div v-if="post.comments.length > 0" class="rounded-xl bg-slate-50 p-2.5 space-y-1.5">
          <div v-for="c in post.comments" :key="c.id" class="text-slate-600">
            <span class="font-medium text-slate-800">{{ c.anonymous_alias }}：</span>
            <span>{{ sanitizeText(c.content) }}</span>
          </div>
        </div>

        <div class="flex gap-2">
          <el-input v-model="commentDrafts[post.id]" size="small" placeholder="留下一句温暖鼓励..." @keyup.enter="handleReply(post)" />
          <el-button size="small" @click="handleReply(post)">回复</el-button>
        </div>
      </div>
    </div>

    <div class="flex justify-end">
      <el-pagination
        background
        layout="prev, pager, next"
        :total="total"
        :page-size="pageSize"
        :current-page="page"
        @current-change="loadPosts"
      />
    </div>
  </div>
</template>
