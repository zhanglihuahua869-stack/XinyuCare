import type { ApiResponse } from "@/types/api";
import type { LoginPayload, RegisterPayload, TokenResult, UserInfo } from "@/types/auth";
import request from "@/utils/request";

export const loginApi = async (payload: LoginPayload): Promise<TokenResult> => {
  const res = await request.post<ApiResponse<TokenResult>>("/auth/login", payload);
  return res.data.data;
};

export const registerApi = async (payload: RegisterPayload): Promise<TokenResult> => {
  const res = await request.post<ApiResponse<TokenResult>>("/auth/register", payload);
  return res.data.data;
};

export const fetchMeApi = async (): Promise<UserInfo> => {
  const res = await request.get<ApiResponse<UserInfo>>("/auth/me");
  return res.data.data;
};
