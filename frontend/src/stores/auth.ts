import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { fetchMeApi, loginApi, registerApi } from "@/api/auth";
import type { LoginPayload, RegisterPayload, UserInfo } from "@/types/auth";
import { clearStoredToken, getStoredToken, setStoredToken } from "@/utils/request";

export const useAuthStore = defineStore("auth", () => {
  const user = ref<UserInfo | null>(null);
  const token = ref<string>(getStoredToken());

  const isAuthenticated = computed<boolean>(() => Boolean(token.value));

  const login = async (payload: LoginPayload): Promise<void> => {
    const result = await loginApi(payload);
    token.value = result.access_token;
    user.value = result.user;
    setStoredToken(result.access_token);
  };

  const register = async (payload: RegisterPayload): Promise<void> => {
    const result = await registerApi(payload);
    token.value = result.access_token;
    user.value = result.user;
    setStoredToken(result.access_token);
  };

  const loadProfile = async (): Promise<void> => {
    if (!token.value) return;
    user.value = await fetchMeApi();
  };

  const logout = (): void => {
    token.value = "";
    user.value = null;
    clearStoredToken();
  };

  return { user, token, isAuthenticated, login, register, loadProfile, logout };
});
