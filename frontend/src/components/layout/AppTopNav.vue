<script setup lang="ts">
import { useRoute, useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";

defineProps<{
  subtitle?: string;
}>();

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();

const navItems = [
  { name: "smartband", label: "手环模拟看板" },
  { name: "assessment", label: "多模态心理评估" },
  { name: "healing", label: "数字疗愈与知识库" },
];

const handleLogout = async (): Promise<void> => {
  authStore.logout();
  await router.push({ name: "login" });
};
</script>

<template>
  <header class="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
    <div class="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
      <div class="flex items-center gap-4">
        <div class="flex items-center gap-2.5">
          <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
            心
          </div>
          <span class="font-bold text-slate-900">心域智护 XinyuCare</span>
        </div>
        <nav class="hidden sm:flex items-center gap-1 rounded-xl bg-slate-100 p-1">
          <button
            v-for="item in navItems"
            :key="item.name"
            type="button"
            class="rounded-lg px-3 py-1.5 text-xs font-medium transition"
            :class="
              route.name === item.name
                ? 'bg-white text-indigo-600 shadow-sm'
                : 'text-slate-600 hover:text-slate-900'
            "
            @click="router.push({ name: item.name })"
          >
            {{ item.label }}
          </button>
        </nav>
      </div>

      <div class="flex items-center gap-3 text-xs text-slate-600">
        <span class="hidden md:inline">{{ authStore.user?.display_name ?? "用户" }}</span>
        <el-button size="small" plain @click="handleLogout">退出登录</el-button>
      </div>
    </div>

    <nav class="flex sm:hidden border-t border-slate-100 bg-white px-4 py-1.5 gap-2">
      <button
        v-for="item in navItems"
        :key="item.name"
        type="button"
        class="flex-1 rounded-lg py-1.5 text-xs font-medium"
        :class="
          route.name === item.name ? 'bg-indigo-50 text-indigo-600' : 'text-slate-600'
        "
        @click="router.push({ name: item.name })"
      >
        {{ item.label }}
      </button>
    </nav>
  </header>
</template>
