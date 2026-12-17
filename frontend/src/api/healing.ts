import type { ApiResponse } from "@/types/api";
import type {
  CommunityCommentItem,
  CommunityPostItem,
  CommunityPostPageResult,
  HealingContentItem,
  HealingLogItem,
  MoodDiaryItem,
  MoodDiaryPageResult,
} from "@/types/healing";
import request from "@/utils/request";

export const getHealingContentsApi = async (category?: string): Promise<HealingContentItem[]> => {
  const res = await request.get<ApiResponse<HealingContentItem[]>>("/healing/contents", {
    params: category ? { category } : undefined,
  });
  return res.data.data;
};

export const submitHealingLogApi = async (payload: {
  content_id: number;
  duration_minutes: number;
  mood_after_score: number;
  note?: string;
}): Promise<HealingLogItem> => {
  const res = await request.post<ApiResponse<HealingLogItem>>("/healing/logs", payload);
  return res.data.data;
};

export const getHealingLogsApi = async (): Promise<HealingLogItem[]> => {
  const res = await request.get<ApiResponse<HealingLogItem[]>>("/healing/logs");
  return res.data.data;
};

export const createMoodDiaryApi = async (payload: {
  mood_tag: string;
  mood_score: number;
  title: string;
  content: string;
}): Promise<MoodDiaryItem> => {
  const res = await request.post<ApiResponse<MoodDiaryItem>>("/healing/diaries", payload);
  return res.data.data;
};

export const getMoodDiariesApi = async (page = 1, pageSize = 8): Promise<MoodDiaryPageResult> => {
  const res = await request.get<ApiResponse<MoodDiaryPageResult>>("/healing/diaries", {
    params: { page, pageSize },
  });
  return res.data.data;
};

export const deleteMoodDiaryApi = async (diaryId: number): Promise<void> => {
  await request.delete(`/healing/diaries/${diaryId}`);
};

export const createCommunityPostApi = async (payload: {
  topic_tag: string;
  content: string;
}): Promise<CommunityPostItem> => {
  const res = await request.post<ApiResponse<CommunityPostItem>>(
    "/healing/community/posts",
    payload
  );
  return res.data.data;
};

export const getCommunityPostsApi = async (
  page = 1,
  pageSize = 8
): Promise<CommunityPostPageResult> => {
  const res = await request.get<ApiResponse<CommunityPostPageResult>>("/healing/community/posts", {
    params: { page, pageSize },
  });
  return res.data.data;
};

export const likeCommunityPostApi = async (postId: number): Promise<number> => {
  const res = await request.post<ApiResponse<{ likes_count: number }>>(
    `/healing/community/posts/${postId}/like`
  );
  return res.data.data.likes_count;
};

export const addCommunityCommentApi = async (
  postId: number,
  content: string
): Promise<CommunityCommentItem> => {
  const res = await request.post<ApiResponse<CommunityCommentItem>>(
    `/healing/community/posts/${postId}/comments`,
    { content }
  );
  return res.data.data;
};

export const deleteCommunityPostApi = async (postId: number): Promise<void> => {
  await request.delete(`/healing/community/posts/${postId}`);
};
