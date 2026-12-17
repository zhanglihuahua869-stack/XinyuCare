export interface AISlotStatus {
  slot: "chat" | "vision" | "asr" | "embedding";
  base_url: string;
  model: string;
  is_configured: boolean;
  api_key_masked: string;
}

export interface AIStatusResult {
  mock_mode: boolean;
  timeout_seconds: number;
  slots: AISlotStatus[];
}
