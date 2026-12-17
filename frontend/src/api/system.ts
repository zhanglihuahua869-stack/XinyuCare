import type { ApiResponse } from "@/types/api";
import type { AIStatusResult } from "@/types/system";
import request from "@/utils/request";

export const getAiStatusApi = async (): Promise<AIStatusResult> => {
  const res = await request.get<ApiResponse<AIStatusResult>>("/system/ai-status");
  return res.data.data;
};
