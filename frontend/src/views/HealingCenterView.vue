<script setup lang="ts">
import { ref } from "vue";
import KnowledgeRagChat from "@/components/healing/KnowledgeRagChat.vue";
import MeditationPlayer from "@/components/healing/MeditationPlayer.vue";
import MoodDiaryPanel from "@/components/healing/MoodDiaryPanel.vue";
import TreeHoleFeed from "@/components/healing/TreeHoleFeed.vue";
import AppTopNav from "@/components/layout/AppTopNav.vue";

const activeTab = ref<string>("meditation");
</script>

<template>
  <div class="min-h-screen bg-slate-50 pb-12">
    <AppTopNav />

    <main class="mx-auto max-w-7xl space-y-5 px-4 pt-5">
      <section class="rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 p-5 text-white shadow-md">
        <h1 class="text-xl font-bold">数字疗愈中心与心理科普知识库</h1>
        <p class="mt-1 text-xs text-white/85">
          集成智能呼吸引导、正念练习打卡、私密情绪日记、匿名树洞社区与 pgvector 心理科普 RAG 问答
        </p>
      </section>

      <section class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="1. 正念冥想与呼吸" name="meditation">
            <MeditationPlayer />
          </el-tab-pane>
          <el-tab-pane label="2. 情绪日记" name="diary">
            <MoodDiaryPanel />
          </el-tab-pane>
          <el-tab-pane label="3. 匿名树洞社区" name="community">
            <TreeHoleFeed />
          </el-tab-pane>
          <el-tab-pane label="4. RAG 心理知识问答" name="rag">
            <KnowledgeRagChat />
          </el-tab-pane>
        </el-tabs>
      </section>
    </main>
  </div>
</template>
