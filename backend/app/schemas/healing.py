from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class HealingContentOut(BaseModel):
    """疗愈引导课程输出。"""

    id: int
    title: str
    category: Literal["breathing", "meditation", "sleep", "cognitive"]
    description: str
    duration_minutes: int
    media_type: str
    guide_steps: str
    target_tag: str
    is_recommended: bool = False


class HealingLogCreate(BaseModel):
    """完成疗愈打卡请求。"""

    content_id: int
    duration_minutes: int = Field(..., ge=1, le=180)
    mood_after_score: int = Field(default=4, ge=1, le=5)
    note: str | None = Field(default=None, max_length=300)


class HealingLogOut(BaseModel):
    """疗愈打卡记录输出。"""

    id: int
    content_id: int
    content_title: str
    duration_minutes: int
    mood_after_score: int
    note: str | None = None
    completed_at: datetime


class MoodDiaryCreate(BaseModel):
    """新增情绪日记请求。"""

    mood_tag: str = Field(..., min_length=1, max_length=32)
    mood_score: int = Field(..., ge=1, le=5)
    title: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=3000)


class MoodDiaryOut(BaseModel):
    """情绪日记输出。"""

    id: int
    mood_tag: str
    mood_score: int
    title: str
    content: str
    created_at: datetime


class MoodDiaryPageOut(BaseModel):
    """情绪日记分页响应。"""

    total: int
    page: int
    page_size: int
    items: list[MoodDiaryOut]


class CommunityCommentCreate(BaseModel):
    """新增树洞评论请求。"""

    content: str = Field(..., min_length=1, max_length=500)


class CommunityCommentOut(BaseModel):
    """树洞评论输出。"""

    id: int
    post_id: int
    anonymous_alias: str
    content: str
    created_at: datetime


class CommunityPostCreate(BaseModel):
    """发布树洞匿名动态请求。"""

    topic_tag: str = Field(default="情绪倾诉", min_length=1, max_length=32)
    content: str = Field(..., min_length=2, max_length=2000)


class CommunityPostOut(BaseModel):
    """树洞动态输出。"""

    id: int
    anonymous_alias: str
    topic_tag: str
    content: str
    likes_count: int
    has_crisis_hint: bool
    is_owner: bool
    crisis_support_banner: str | None = None
    comments: list[CommunityCommentOut] = Field(default_factory=list)
    created_at: datetime


class CommunityPostPageOut(BaseModel):
    """树洞社区分页响应。"""

    total: int
    page: int
    page_size: int
    items: list[CommunityPostOut]
