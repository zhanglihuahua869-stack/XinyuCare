export type ScaleCode = "PHQ-9" | "GAD-7";
export type RiskLevel = "low" | "moderate" | "high";

export interface ScaleOptionItem {
  label: string;
  score: number;
}

export interface ScaleQuestionItem {
  index: number;
  question: string;
  options: ScaleOptionItem[];
}

export interface ScaleTemplate {
  code: ScaleCode;
  name: string;
  description: string;
  max_score: number;
  questions: ScaleQuestionItem[];
}

export interface ScaleRecordResult {
  id: number;
  scale_code: ScaleCode;
  scale_name: string;
  total_score: number;
  max_score: number;
  severity_level: string;
  interpretation: string;
  created_at: string;
}

export interface ScaleChatTurnResult {
  reply: string;
  suggested_score: number | null;
  next_step: number;
  used_ai_mock_engine: boolean;
}

export interface ModalityAnalysisResult {
  modality: "expression" | "htp" | "voice";
  emotion_label: string;
  valence_score: number;
  stress_clues: string[];
  summary: string;
  transcript: string | null;
  model_used: string;
  used_ai_mock_engine: boolean;
}

export interface RadarDimension {
  dimension: string;
  score: number;
}

export interface AssessmentResult {
  id: number;
  modalities_used: string[];
  scale_summary: Record<string, unknown> | null;
  expression_result: ModalityAnalysisResult | null;
  htp_result: ModalityAnalysisResult | null;
  voice_result: ModalityAnalysisResult | null;
  wearable_snapshot: Record<string, unknown> | null;
  overall_score: number;
  risk_level: RiskLevel;
  headline: string;
  fusion_summary: string;
  radar_dimensions: RadarDimension[];
  recommendations: string[];
  model_used: string;
  used_ai_mock_engine: boolean;
  disclaimer: string;
  created_at: string;
}

export interface AssessmentPageResult {
  total: number;
  page: number;
  page_size: number;
  items: AssessmentResult[];
}
