from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import ApiResponse, ok
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.healing import (
    CommunityCommentCreate,
    CommunityCommentOut,
    CommunityPostCreate,
    CommunityPostOut,
    CommunityPostPageOut,
    HealingContentOut,
    HealingLogCreate,
    HealingLogOut,
    MoodDiaryCreate,
    MoodDiaryOut,
    MoodDiaryPageOut,
)
from app.services.healing_service import (
    add_community_comment,
    create_community_post,
    create_healing_log,
    create_mood_diary,
    delete_community_post,
    delete_mood_diary,
    like_community_post,
    list_community_posts,
    list_healing_contents,
    list_healing_logs,
    list_mood_diaries,
)

router = APIRouter(prefix="/healing", tags=["数字疗愈与社区日记"])


@router.get("/contents", response_model=ApiResponse[list[HealingContentOut]])
async def get_healing_contents(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    category: str | None = Query(default=None),
) -> ApiResponse[list[HealingContentOut]]:
    """获取正念与呼吸引导课程（自动结合最新体征与评估推荐）。"""
    return ok(await list_healing_contents(db, current_user.id, category))


@router.post("/logs", response_model=ApiResponse[HealingLogOut])
async def submit_healing_log(
    payload: HealingLogCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[HealingLogOut]:
    """提交疗愈练习完成打卡记录。"""
    return ok(await create_healing_log(db, current_user.id, payload), message="已完成本次疗愈打卡")


@router.get("/logs", response_model=ApiResponse[list[HealingLogOut]])
async def get_healing_logs(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[HealingLogOut]]:
    """查询个人近期疗愈打卡记录。"""
    return ok(await list_healing_logs(db, current_user.id))


@router.post("/diaries", response_model=ApiResponse[MoodDiaryOut])
async def add_mood_diary(
    payload: MoodDiaryCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[MoodDiaryOut]:
    """新增个人情绪日记。"""
    return ok(await create_mood_diary(db, current_user.id, payload), message="情绪日记已保存")


@router.get("/diaries", response_model=ApiResponse[MoodDiaryPageOut])
async def get_mood_diaries(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=50),
) -> ApiResponse[MoodDiaryPageOut]:
    """分页查询个人情绪日记。"""
    total, items = await list_mood_diaries(db, current_user.id, page, page_size)
    return ok(MoodDiaryPageOut(total=total, page=page, page_size=page_size, items=items))


@router.delete("/diaries/{diary_id}", response_model=ApiResponse[None])
async def remove_mood_diary(
    diary_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[None]:
    """删除本人名下情绪日记。"""
    await delete_mood_diary(db, current_user.id, diary_id)
    return ok(None, message="日记已删除")


@router.post("/community/posts", response_model=ApiResponse[CommunityPostOut])
async def publish_community_post(
    payload: CommunityPostCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CommunityPostOut]:
    """发布树洞匿名动态（带危机词识别与热线关怀引导）。"""
    return ok(await create_community_post(db, current_user.id, payload), message="发布成功")


@router.get("/community/posts", response_model=ApiResponse[CommunityPostPageOut])
async def get_community_posts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=50),
) -> ApiResponse[CommunityPostPageOut]:
    """分页获取树洞匿名社区列表。"""
    total, items = await list_community_posts(db, current_user.id, page, page_size)
    return ok(CommunityPostPageOut(total=total, page=page, page_size=page_size, items=items))


@router.post("/community/posts/{post_id}/like", response_model=ApiResponse[dict[str, int]])
async def hug_community_post(
    post_id: int,
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[dict[str, int]]:
    """为树洞动态送出一个温暖拥抱（点赞）。"""
    likes = await like_community_post(db, post_id)
    return ok({"likes_count": likes})


@router.post("/community/posts/{post_id}/comments", response_model=ApiResponse[CommunityCommentOut])
async def reply_community_post(
    post_id: int,
    payload: CommunityCommentCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CommunityCommentOut]:
    """发表树洞暖心鼓励评论。"""
    return ok(await add_community_comment(db, current_user.id, post_id, payload.content))


@router.delete("/community/posts/{post_id}", response_model=ApiResponse[None])
async def remove_community_post(
    post_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[None]:
    """删除本人发布的树洞动态。"""
    await delete_community_post(db, current_user.id, post_id)
    return ok(None, message="动态已删除")
