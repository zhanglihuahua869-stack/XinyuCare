import axios, { AxiosError } from "axios";
import { ElMessage } from "element-plus";

const TOKEN_STORAGE_KEY = "xinyucare_access_token";

export const getStoredToken = (): string => {
  return localStorage.getItem(TOKEN_STORAGE_KEY) ?? "";
};

export const setStoredToken = (token: string): void => {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
};

export const clearStoredToken = (): void => {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
};

const request = axios.create({
  baseURL: "/api",
  timeout: 35000,
});

// 请求拦截器：统一附带 JWT Bearer Token
request.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

interface ErrorPayload {
  message?: string;
}

// 响应拦截器：统一处理 401 失效与业务错误弹窗
request.interceptors.response.use(
  (response) => {
    const body = response.data as { code?: number; message?: string };
    if (typeof body.code === "number" && body.code !== 0) {
      const msg = body.message ?? "请求处理失败";
      ElMessage.error(msg);
      return Promise.reject(new Error(msg));
    }
    return response;
  },
  (error: AxiosError<ErrorPayload>) => {
    const status = error.response?.status;
    const msg = error.response?.data?.message ?? error.message ?? "网络请求异常";
    if (status === 401) {
      clearStoredToken();
      if (!window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    ElMessage.error(msg);
    return Promise.reject(error);
  }
);

export default request;
