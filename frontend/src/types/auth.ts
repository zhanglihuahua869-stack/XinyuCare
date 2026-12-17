export interface UserProfile {
  age: number | null;
  gender: string | null;
  baseline_resting_hr: number;
  baseline_sleep_hours: number;
  active_mock_scenario: string;
}

export interface UserInfo {
  id: number;
  username: string;
  display_name: string;
  role: "user" | "doctor" | "admin";
  profile: UserProfile | null;
}

export interface TokenResult {
  access_token: string;
  token_type: string;
  user: UserInfo;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface RegisterPayload {
  username: string;
  password: string;
  display_name: string;
}
