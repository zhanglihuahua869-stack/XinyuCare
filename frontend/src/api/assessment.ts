import type { ApiResponse } from "@/types/api";
import type {
  AssessmentPageResult,
  AssessmentResult,
  ModalityAnalysisResult,
  ScaleChatTurnResult,
  ScaleCode,
  ScaleRecordResult,
  ScaleTemplate,
} from "@/types/assessment";
import request from "@/utils/request";

export const getScaleTemplatesApi = async (): Promise<ScaleTemplate[]> => {
  const res = await request.get<ApiResponse<ScaleTemplate[]>>("/assessments/scales");
  return res.data.data;
};

export const submitScaleApi = async (
  scale_code: ScaleCode,
  answers: number[]
): Promise<ScaleRecordResult> => {
  const res = await request.post<ApiResponse<ScaleRecordResult>>("/assessments/scales/submit", {
    scale_code,
    answers,
  });
  return res.data.data;
};

export const chatScaleTurnApi = async (
  scale_code: ScaleCode,
  current_step: number,
  user_message: string
): Promise<ScaleChatTurnResult> => {
  const res = await request.post<ApiResponse<ScaleChatTurnResult>>(
    "/assessments/scales/chat-turn",
    { scale_code, current_step, user_message }
  );
  return res.data.data;
};

const uploadMedia = async (
  endpoint: string,
  file: Blob,
  filename: string
): Promise<ModalityAnalysisResult> => {
  const form = new FormData();
  form.append("file", file, filename);
  const res = await request.post<ApiResponse<ModalityAnalysisResult>>(endpoint, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data.data;
};

export const analyzeExpressionApi = (file: Blob, filename: string) =>
  uploadMedia("/assessments/expression", file, filename);

export const analyzeHtpApi = (file: Blob, filename: string) =>
  uploadMedia("/assessments/htp", file, filename);

export const analyzeVoiceApi = (file: Blob, filename: string) =>
  uploadMedia("/assessments/voice", file, filename);

export const runFusionAssessmentApi = async (payload: {
  scale_record_id?: number;
  expression_result?: ModalityAnalysisResult | null;
  htp_result?: ModalityAnalysisResult | null;
  voice_result?: ModalityAnalysisResult | null;
  include_wearable?: boolean;
}): Promise<AssessmentResult> => {
  const res = await request.post<ApiResponse<AssessmentResult>>("/assessments/fusion", payload);
  return res.data.data;
};

export const getAssessmentHistoryApi = async (
  page = 1,
  pageSize = 10
): Promise<AssessmentPageResult> => {
  const res = await request.get<ApiResponse<AssessmentPageResult>>("/assessments/history", {
    params: { page, pageSize },
  });
  return res.data.data;
};
