from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.response import ApiException
from app.models.assessment import Assessment
from app.models.healing import (
    CommunityComment,
    CommunityPost,
    HealingContent,
    HealingLog,
    MoodDiary,
)
from app.models.wearable import WearableRecord
from app.schemas.healing import (
    CommunityCommentOut,
    CommunityPostCreate,
    CommunityPostOut,
    HealingContentOut,
    HealingLogCreate,
    HealingLogOut,
    MoodDiaryCreate,
    MoodDiaryOut,
)

CRISIS_KEYWORDS = (
    "不想活",
    "想死",
    "自杀",
    "轻生",
    "割腕",
    "跳楼",
    "结束生命",
    "活不下去",
)

CRISIS_SUPPORT_BANNER = (
    "温暖提示：我们注意到这段文字中可能流露出沉重与痛苦。"
    "你并不需要一个人扛下所有，请立刻联系信任的亲友，或拨打全国 24 小时免费心理援助热线："
    "400-161-9995 / 12356，让专业陪伴人员第一时间支持你。"
)

_SEED_HEALING_CONTENTS: list[dict] = [
    {
        "title": "4-7-8 副交感减压呼吸",
        "category": "breathing",
        "description": "通过延长呼气节奏平复交感神经兴奋，缓解胸闷心慌与急性焦虑。",
        "duration_minutes": 3,
        "media_type": "breathing-anim",
        "guide_steps": "吸气 4 秒 → 屏息 7 秒 → 缓慢呼气 8 秒，跟随界面圆环完成 4 轮循环。",
        "target_tag": "anxiety",
    },
    {
        "title": "睡前身体扫描正念冥想",
        "category": "sleep",
        "description": "从脚趾到头顶逐部位觉察与放松肌肉紧张，改善入睡困难与浅睡。",
        "duration_minutes": 10,
        "media_type": "audio-guide",
        "guide_steps": "平躺闭眼，跟随节奏依次放松双脚、小腿、肩颈与眉心，接纳思绪飘过而不评判。",
        "target_tag": "insomnia",
    },
    {
        "title": "5-4-3-2-1 感官着陆练习",
        "category": "meditation",
        "description": "在思绪反刍或情绪失控时，用五感快速把注意力拉回安全当下。",
        "duration_minutes": 5,
        "media_type": "guided",
        "guide_steps": "说出看到的 5 样物品 → 触摸到的 4 种触感 → 听到的 3 种声音 → 2 种气味 → 1 次深呼吸。",
        "target_tag": "anxiety",
    },
    {
        "title": "认知解离与自我关怀练习",
        "category": "cognitive",
        "description": "区分“客观事实”与“自我苛责想法”，练习像对待好朋友一样善待自己。",
        "duration_minutes": 8,
        "media_type": "guided",
        "guide_steps": "写下困扰念头 → 在前面加上“我注意到我有一个想法是……” → 写下一句对自己的安抚话语。",
        "target_tag": "general",
    },
]


def detect_crisis_keywords(text: str) -> bool:
    """检测文本中是否包含高危自伤/轻生求助关键词。"""
    normalized = text.strip().lower()
    return any(kw in normalized for kw in CRISIS_KEYWORDS)


async def ensure_seed_healing_contents(db: AsyncSession) -> None:
    """初始化默认正念与呼吸疗愈课程。"""
    exists = await db.execute(select(HealingContent.id).limit(1))
    if exists.scalar_one_or_none() is not None:
        return
    for item in _SEED_HEALING_CONTENTS:
        db.add(HealingContent(**item))
    await db.commit()


async def _infer_recommended_tags(db: AsyncSession, user_id: int) -> set[str]:
    """根据用户最新手环压力/睡眠及评估风险推断推荐疗愈标签。"""
    tags: set[str] = set()
    wearable = (
        await db.execute(
            select(WearableRecord)
            .where(WearableRecord.user_id == user_id)
            .order_by(WearableRecord.record_date.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if wearable:
        if wearable.stress_level >= 55 or wearable.heart_rate >= 85:
            tags.add("anxiety")
        if wearable.sleep_hours < 6.5:
            tags.add("insomnia")

    assess = (
        await db.execute(
            select(Assessment)
            .where(Assessment.user_id == user_id)
            .order_by(Assessment.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if assess and assess.risk_level in ("moderate", "high"):
        tags.add("anxiety")

    if not tags:
        tags.add("general")
    return tags


async def list_healing_contents(
    db: AsyncSession,
    user_id: int,
    category: str | None = None,
) -> list[HealingContentOut]:
    """获取疗愈课程列表并标记基于当前身心状态的推荐课程。"""
    await ensure_seed_healing_contents(db)
    rec_tags = await _infer_recommended_tags(db, user_id)

    stmt = select(HealingContent).where(HealingContent.is_active.is_(True))
    if category:
        stmt = stmt.where(HealingContent.category == category)
    stmt = stmt.order_by(HealingContent.id.asc())

    rows = (await db.execute(stmt)).scalars().all()
    results = [
        HealingContentOut(
            id=c.id,
            title=c.title,
            category=c.category,  # type: ignore[arg-type]
            description=c.description,
            duration_minutes=c.duration_minutes,
            media_type=c.media_type,
            guide_steps=c.guide_steps,
            target_tag=c.target_tag,
            is_recommended=c.target_tag in rec_tags,
        )
        for c in rows
    ]
    results.sort(key=lambda item: not item.is_recommended)
    return results


async def create_healing_log(
    db: AsyncSession,
    user_id: int,
    payload: HealingLogCreate,
) -> HealingLogOut:
    """记录用户完成一次冥想/呼吸引导打卡。"""
    content = (
        await db.execute(select(HealingContent).where(HealingContent.id == payload.content_id))
    ).scalar_one_or_none()
    if content is None:
        raise ApiException("疗愈课程不存在", code=4042, status_code=404)

    log = HealingLog(
        user_id=user_id,
        content_id=payload.content_id,
        duration_minutes=payload.duration_minutes,
        mood_after_score=payload.mood_after_score,
        note=payload.note,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return HealingLogOut(
        id=log.id,
        content_id=log.content_id,
        content_title=content.title,
        duration_minutes=log.duration_minutes,
        mood_after_score=log.mood_after_score,
        note=log.note,
        completed_at=log.completed_at,
    )


async def list_healing_logs(db: AsyncSession, user_id: int, limit: int = 10) -> list[HealingLogOut]:
    """查询用户最近疗愈练习打卡记录。"""
    stmt = (
        select(HealingLog, HealingContent.title)
        .join(HealingContent, HealingLog.content_id == HealingContent.id)
        .where(HealingLog.user_id == user_id)
        .order_by(desc(HealingLog.completed_at), desc(HealingLog.id))
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    return [
        HealingLogOut(
            id=log.id,
            content_id=log.content_id,
            content_title=title,
            duration_minutes=log.duration_minutes,
            mood_after_score=log.mood_after_score,
            note=log.note,
            completed_at=log.completed_at,
        )
        for log, title in rows
    ]


async def create_mood_diary(
    db: AsyncSession,
    user_id: int,
    payload: MoodDiaryCreate,
) -> MoodDiaryOut:
    """保存用户个人情绪日记。"""
    diary = MoodDiary(
        user_id=user_id,
        mood_tag=payload.mood_tag.strip(),
        mood_score=payload.mood_score,
        title=payload.title.strip(),
        content=payload.content.strip(),
    )
    db.add(diary)
    await db.commit()
    await db.refresh(diary)
    return MoodDiaryOut(
        id=diary.id,
        mood_tag=diary.mood_tag,
        mood_score=diary.mood_score,
        title=diary.title,
        content=diary.content,
        created_at=diary.created_at,
    )


async def list_mood_diaries(
    db: AsyncSession,
    user_id: int,
    page: int,
    page_size: int,
) -> tuple[int, list[MoodDiaryOut]]:
    """分页查询个人情绪日记列表。"""
    total = int(
        (
            await db.execute(
                select(func.count()).select_from(MoodDiary).where(MoodDiary.user_id == user_id)
            )
        ).scalar_one()
    )
    stmt = (
        select(MoodDiary)
        .where(MoodDiary.user_id == user_id)
        .order_by(desc(MoodDiary.created_at), desc(MoodDiary.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return total, [
        MoodDiaryOut(
            id=d.id,
            mood_tag=d.mood_tag,
            mood_score=d.mood_score,
            title=d.title,
            content=d.content,
            created_at=d.created_at,
        )
        for d in rows
    ]


async def delete_mood_diary(db: AsyncSession, user_id: int, diary_id: int) -> None:
    """删除本人名下的情绪日记，防止越权删改他人记录。"""
    diary = (
        await db.execute(
            select(MoodDiary).where(MoodDiary.id == diary_id, MoodDiary.user_id == user_id)
        )
    ).scalar_one_or_none()
    if diary is None:
        raise ApiException("日记不存在或无权删除", code=4043, status_code=404)
    await db.delete(diary)
    await db.commit()


def _make_anonymous_alias(user_id: int) -> str:
    """生成稳定的树洞匿名代号（避免暴露真实账号）。"""
    animals = ["夜航鲸", "林间鹿", "云朵猫", "微光鸟", "星河兔", "暖茶熊"]
    return f"{animals[user_id % len(animals)]}#{100 + (user_id * 17) % 899}"


async def create_community_post(
    db: AsyncSession,
    user_id: int,
    payload: CommunityPostCreate,
) -> CommunityPostOut:
    """发布树洞匿名动态并执行危机关键词安全关怀识别。"""
    cleaned_content = payload.content.strip()
    has_crisis = detect_crisis_keywords(cleaned_content)
    post = CommunityPost(
        user_id=user_id,
        anonymous_alias=_make_anonymous_alias(user_id),
        topic_tag=payload.topic_tag.strip(),
        content=cleaned_content,
        has_crisis_hint=has_crisis,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return CommunityPostOut(
        id=post.id,
        anonymous_alias=post.anonymous_alias,
        topic_tag=post.topic_tag,
        content=post.content,
        likes_count=post.likes_count,
        has_crisis_hint=post.has_crisis_hint,
        is_owner=True,
        crisis_support_banner=CRISIS_SUPPORT_BANNER if has_crisis else None,
        comments=[],
        created_at=post.created_at,
    )


async def list_community_posts(
    db: AsyncSession,
    current_user_id: int,
    page: int,
    page_size: int,
) -> tuple[int, list[CommunityPostOut]]:
    """分页查询树洞社区匿名动态及关联评论。"""
    total = int(
        (await db.execute(select(func.count()).select_from(CommunityPost))).scalar_one()
    )
    posts = list(
        (
            await db.execute(
                select(CommunityPost)
                .order_by(desc(CommunityPost.created_at), desc(CommunityPost.id))
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    if not posts:
        return total, []

    post_ids = [p.id for p in posts]
    comments_rows = (
        (
            await db.execute(
                select(CommunityComment)
                .where(CommunityComment.post_id.in_(post_ids))
                .order_by(CommunityComment.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    comments_by_post: dict[int, list[CommunityCommentOut]] = {}
    for c in comments_rows:
        comments_by_post.setdefault(c.post_id, []).append(
            CommunityCommentOut(
                id=c.id,
                post_id=c.post_id,
                anonymous_alias=c.anonymous_alias,
                content=c.content,
                created_at=c.created_at,
            )
        )

    return total, [
        CommunityPostOut(
            id=p.id,
            anonymous_alias=p.anonymous_alias,
            topic_tag=p.topic_tag,
            content=p.content,
            likes_count=p.likes_count,
            has_crisis_hint=p.has_crisis_hint,
            is_owner=(p.user_id == current_user_id),
            crisis_support_banner=CRISIS_SUPPORT_BANNER if p.has_crisis_hint else None,
            comments=comments_by_post.get(p.id, []),
            created_at=p.created_at,
        )
        for p in posts
    ]


async def like_community_post(db: AsyncSession, post_id: int) -> int:
    """给树洞动态点赞拥抱并返回最新点赞数。"""
    post = (
        await db.execute(select(CommunityPost).where(CommunityPost.id == post_id))
    ).scalar_one_or_none()
    if post is None:
        raise ApiException("树洞动态不存在", code=4044, status_code=404)
    post.likes_count += 1
    await db.commit()
    return post.likes_count


async def add_community_comment(
    db: AsyncSession,
    user_id: int,
    post_id: int,
    content: str,
) -> CommunityCommentOut:
    """在树洞动态下发表温暖鼓励评论。"""
    post = (
        await db.execute(select(CommunityPost.id).where(CommunityPost.id == post_id))
    ).scalar_one_or_none()
    if post is None:
        raise ApiException("树洞动态不存在", code=4044, status_code=404)

    comment = CommunityComment(
        post_id=post_id,
        user_id=user_id,
        anonymous_alias=_make_anonymous_alias(user_id),
        content=content.strip(),
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return CommunityCommentOut(
        id=comment.id,
        post_id=comment.post_id,
        anonymous_alias=comment.anonymous_alias,
        content=comment.content,
        created_at=comment.created_at,
    )


async def delete_community_post(db: AsyncSession, user_id: int, post_id: int) -> None:
    """删除本人发布的树洞动态。"""
    post = (
        await db.execute(
            select(CommunityPost).where(
                CommunityPost.id == post_id, CommunityPost.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    if post is None:
        raise ApiException("动态不存在或无权删除", code=4045, status_code=404)
    await db.delete(post)
    await db.commit()
