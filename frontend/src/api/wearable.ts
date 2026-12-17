import type { ApiResponse } from "@/types/api";
import type {
  ScenarioCode,
  ScenarioOption,
  WearableAiReport,
  WearableHistoryResult,
  WearableRealtimePoint,
} from "@/types/wearable";
import request from "@/utils/request";

export const getScenariosApi = async (): Promise<ScenarioOption[]> => {
  const res = await request.get<ApiResponse<ScenarioOption[]>>("/wearables/scenarios");
  return res.data.data;
};

export const switchMockSessionApi = async (
  scenario: ScenarioCode,
  days = 30
): Promise<WearableHistoryResult> => {
  const res = await request.post<ApiResponse<WearableHistoryResult>>("/wearables/mock-session", {
    scenario,
    days,
  });
  return res.data.data;
};

export const getRealtimeVitalsApi = async (
  scenario?: ScenarioCode
): Promise<WearableRealtimePoint> => {
  const res = await request.get<ApiResponse<WearableRealtimePoint>>("/wearables/realtime", {
    params: scenario ? { scenario } : undefined,
  });
  return res.data.data;
};

export const getWearableHistoryApi = async (days = 30): Promise<WearableHistoryResult> => {
  const res = await request.get<ApiResponse<WearableHistoryResult>>("/wearables/history", {
    params: { days },
  });
  return res.data.data;
};

export const evaluateWearableAiApi = async (
  days = 7,
  scenario?: ScenarioCode
): Promise<WearableAiReport> => {
  const res = await request.post<ApiResponse<WearableAiReport>>("/wearables/ai-evaluate", {
    days,
    scenario,
  });
  return res.data.data;
};
