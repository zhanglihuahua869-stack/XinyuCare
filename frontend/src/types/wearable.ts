export type ScenarioCode = "normal" | "anxiety" | "insomnia";

export interface ScenarioOption {
  code: ScenarioCode;
  name: string;
  description: string;
  virtual_device_name: string;
  virtual_model: string;
  tag_type: "success" | "warning" | "danger";
}

export interface WearableRealtimePoint {
  timestamp: string;
  scenario: ScenarioCode;
  source_type: string;
  device_name: string;
  is_mock: boolean;
  heart_rate: number;
  blood_oxygen: number;
  temperature: number;
  stress_level: number;
  steps: number;
  calories: number;
  sleep_hours: number;
  deep_sleep_hours: number;
  warning_flags: string[];
}

export interface WearableDailyItem {
  record_date: string;
  source_type: string;
  scenario_code: string | null;
  is_mock: boolean;
  heart_rate: number;
  blood_oxygen: number;
  temperature: number;
  stress_level: number;
  steps: number;
  calories: number;
  sleep_hours: number;
  deep_sleep_hours: number;
}

export interface WearableHistoryResult {
  scenario: ScenarioCode;
  is_mock: boolean;
  items: WearableDailyItem[];
}

export interface EvaluationDimension {
  category: string;
  status: "good" | "attention" | "warning";
  score: number;
  summary: string;
  recommendations: string[];
}

export interface WearableAiReport {
  generated_at: string;
  scenario: ScenarioCode;
  is_mock_data: boolean;
  used_ai_mock_engine: boolean;
  model_used: string;
  overall_score: number;
  risk_level: "low" | "moderate" | "high";
  headline: string;
  summary: string;
  dimensions: EvaluationDimension[];
  disclaimer: string;
}
