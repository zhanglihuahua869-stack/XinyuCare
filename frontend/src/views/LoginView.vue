<script setup lang="ts">
import { ElMessage, type FormInstance, type FormRules } from "element-plus";
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = useRouter();
const authStore = useAuthStore();
const formRef = ref<FormInstance>();
const isRegisterMode = ref<boolean>(false);
const loading = ref<boolean>(false);

const formModel = reactive({
  username: "",
  password: "",
  display_name: "",
});

const rules: FormRules = {
  username: [
    { required: true, message: "请输入用户名", trigger: "blur" },
    { min: 3, max: 32, message: "用户名长度 3~32 位", trigger: "blur" },
  ],
  password: [
    { required: true, message: "请输入密码", trigger: "blur" },
    { min: 6, max: 64, message: "密码长度至少 6 位", trigger: "blur" },
  ],
  display_name: [
    {
      validator: (_rule, value: string, callback) => {
        if (isRegisterMode.value && !value.trim()) {
          callback(new Error("请输入昵称"));
          return;
        }
        callback();
      },
      trigger: "blur",
    },
  ],
};

const fillDemoAccount = (): void => {
  isRegisterMode.value = false;
  formModel.username = "demo";
  formModel.password = "123456";
};

const handleSubmit = async (): Promise<void> => {
  await formRef.value?.validate();
  loading.value = true;
  try {
    if (isRegisterMode.value) {
      await authStore.register({
        username: formModel.username,
        password: formModel.password,
        display_name: formModel.display_name,
      });
      ElMessage.success("注册成功，已自动登录");
    } else {
      await authStore.login({
        username: formModel.username,
        password: formModel.password,
      });
      ElMessage.success("登录成功");
    }
    await router.push({ name: "smartband" });
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-cyan-50 px-4">
    <div class="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl border border-slate-100 md:p-8">
      <div class="mb-6 text-center">
        <div class="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-600 text-white text-xl font-bold shadow">
          心
        </div>
        <h1 class="text-2xl font-bold text-slate-900">心域智护 XinyuCare</h1>
        <p class="mt-1 text-sm text-slate-500">AI 心理检测与可穿戴生理协同平台</p>
      </div>

      <el-form ref="formRef" :model="formModel" :rules="rules" label-position="top" @submit.prevent="handleSubmit">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="formModel.username" placeholder="请输入用户名（如 demo）" size="large" />
        </el-form-item>
        <el-form-item v-if="isRegisterMode" label="显示昵称" prop="display_name">
          <el-input v-model="formModel.display_name" placeholder="请输入显示昵称" size="large" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="formModel.password" type="password" show-password placeholder="请输入密码（默认 123456）" size="large" />
        </el-form-item>

        <div class="mt-4 flex flex-col gap-2">
          <el-button type="primary" size="large" :loading="loading" class="w-full" native-type="submit">
            {{ isRegisterMode ? "注册并进入平台" : "登录平台" }}
          </el-button>
          <el-button v-if="!isRegisterMode" plain size="large" class="w-full !ml-0" @click="fillDemoAccount">
            一键填充演示账号 (demo / 123456)
          </el-button>
        </div>
      </el-form>

      <div class="mt-5 flex items-center justify-between text-xs text-slate-500">
        <span>阶段一：手环模拟看板 &amp; AI 健康评估</span>
        <button type="button" class="text-indigo-600 hover:underline font-medium" @click="isRegisterMode = !isRegisterMode">
          {{ isRegisterMode ? "已有账号？去登录" : "没有账号？注册" }}
        </button>
      </div>
    </div>
  </div>
</template>
