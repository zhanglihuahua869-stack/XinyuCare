from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utc_now() -> datetime:
    """返回当前 UTC 时间。"""
    return datetime.now(UTC)


class HealingContent(Base):
    """数字疗愈课程与正念引导资源表。"""

    __tablename__ = "healing_contents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )  # breathing | meditation | sleep | cognitive
    description: Mapped[str] = mapped_column(Text, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    media_type: Mapped[str] = mapped_column(String(24), default="guided", nullable=False)
    guide_steps: Mapped[str] = mapped_column(Text, nullable=False)
    target_tag: Mapped[str] = mapped_column(String(32), default="general", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )


class HealingLog(Base):
    """用户疗愈练习打卡记录表。"""

    __tablename__ = "healing_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content_id: Mapped[int] = mapped_column(
        ForeignKey("healing_contents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    mood_after_score: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )


class MoodDiary(Base):
    """用户个人情绪日记表（仅限本人访问与删除）。"""

    __tablename__ = "mood_diaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mood_tag: Mapped[str] = mapped_column(String(32), nullable=False)
    mood_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 1~5
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )


class CommunityPost(Base):
    """树洞匿名互助社区动态表。"""

    __tablename__ = "community_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    anonymous_alias: Mapped[str] = mapped_column(String(40), nullable=False)
    topic_tag: Mapped[str] = mapped_column(String(32), default="情绪倾诉", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    has_crisis_hint: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )


class CommunityComment(Base):
    """树洞社区温暖鼓励评论表。"""

    __tablename__ = "community_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    post_id: Mapped[int] = mapped_column(
        ForeignKey("community_posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    anonymous_alias: Mapped[str] = mapped_column(String(40), nullable=False)
    content: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
