export type HealingCategory = "breathing" | "meditation" | "sleep" | "cognitive";

export interface HealingContentItem {
  id: number;
  title: string;
  category: HealingCategory;
  description: string;
  duration_minutes: number;
  media_type: string;
  guide_steps: string;
  target_tag: string;
  is_recommended: boolean;
}

export interface HealingLogItem {
  id: number;
  content_id: number;
  content_title: string;
  duration_minutes: number;
  mood_after_score: number;
  note: string | null;
  completed_at: string;
}

export interface MoodDiaryItem {
  id: number;
  mood_tag: string;
  mood_score: number;
  title: string;
  content: string;
  created_at: string;
}

export interface MoodDiaryPageResult {
  total: number;
  page: number;
  page_size: number;
  items: MoodDiaryItem[];
}

export interface CommunityCommentItem {
  id: number;
  post_id: number;
  anonymous_alias: string;
  content: string;
  created_at: string;
}

export interface CommunityPostItem {
  id: number;
  anonymous_alias: string;
  topic_tag: string;
  content: string;
  likes_count: number;
  has_crisis_hint: boolean;
  is_owner: boolean;
  crisis_support_banner: string | null;
  comments: CommunityCommentItem[];
  created_at: string;
}

export interface CommunityPostPageResult {
  total: number;
  page: number;
  page_size: number;
  items: CommunityPostItem[];
}
