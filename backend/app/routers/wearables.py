from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import ApiResponse, ok
from app.core.security import get_current_user
from app.models.user import PatientProfile, User
from app.models.wearable import WearableRecord
from app.schemas.wearable import (
    MockSessionRequest,
    ScenarioCode,
    ScenarioOption,
    WearableAiReportOut,
    WearableDailyItem,
    WearableEvalRequest,
    WearableHistoryOut,
    WearableRealtimePoint,
)
from app.services.wearable_eval_service import evaluate_wearable_records
from app.services.wearable_simulator import (
    ensure_mock_session_history,
    generate_smooth_realtime_point,
    list_scenarios,
)

router = APIRouter(prefix="/wearables", tags=["可穿戴设备与模拟引擎"])


async def _get_user_profile_and_scenario(
    db: AsyncSession, user_id: int, override: ScenarioCode | None = None
) -> tuple[PatientProfile | None, ScenarioCode]:
    """获取用户档案及当前激活的演示剧本编码。"""
    res = await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))
    profile = res.scalar_one_or_none()
    scenario: ScenarioCode = override or (
        profile.active_mock_scenario if profile else "normal"  # type: ignore[assignment]
    )
    if scenario not in ("normal", "anxiety", "insomnia"):
        scenario = "normal"
    return profile, scenario


@router.get("/scenarios", response_model=ApiResponse[list[ScenarioOption]])
async def get_scenarios(
    _current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[list[ScenarioOption]]:
    """获取所有可用的手环演示剧本。"""
    return ok(list_scenarios())


@router.post("/mock-session", response_model=ApiResponse[WearableHistoryOut])
async def switch_mock_session(
    payload: MockSessionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[WearableHistoryOut]:
    """切换演示剧本并重建模拟历史体征数据。"""
    _device, records = await ensure_mock_session_history(
        db=db,
        user_id=current_user.id,
        scenario=payload.scenario,
        days=payload.days,
    )
    items = [
        WearableDailyItem(
            record_date=r.record_date,
            source_type=r.source_type,
            scenario_code=r.scenario_code,
            is_mock=r.is_mock,
            heart_rate=r.heart_rate,
            blood_oxygen=r.blood_oxygen,
            temperature=r.temperature,
            stress_level=r.stress_level,
            steps=r.steps,
            calories=r.calories,
            sleep_hours=r.sleep_hours,
            deep_sleep_hours=r.deep_sleep_hours,
        )
        for r in records
    ]
    return ok(
        WearableHistoryOut(scenario=payload.scenario, is_mock=True, items=items),
        message=f"已切换至演示剧本：{payload.scenario}",
    )


@router.get("/realtime", response_model=ApiResponse[WearableRealtimePoint])
async def get_realtime_vitals(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    scenario: ScenarioCode | None = Query(default=None),
) -> ApiResponse[WearableRealtimePoint]:
    """获取最新一帧平滑模拟手环实时体征点。"""
    _profile, active_scenario = await _get_user_profile_and_scenario(db, current_user.id, scenario)
    return ok(generate_smooth_realtime_point(current_user.id, active_scenario))


@router.get("/history", response_model=ApiResponse[WearableHistoryOut])
async def get_wearable_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=3, le=90),
) -> ApiResponse[WearableHistoryOut]:
    """查询用户近 N 天的手环体征历史趋势（若尚无记录则按当前剧本自动初始化）。"""
    _profile, active_scenario = await _get_user_profile_and_scenario(db, current_user.id)
    stmt = (
        select(WearableRecord)
        .where(WearableRecord.user_id == current_user.id)
        .order_by(WearableRecord.record_date.asc())
    )
    records = list((await db.execute(stmt)).scalars().all())
    if not records:
        _dev, records = await ensure_mock_session_history(
            db=db, user_id=current_user.id, scenario=active_scenario, days=days
        )

    sliced = records[-days:]
    items = [
        WearableDailyItem(
            record_date=r.record_date,
            source_type=r.source_type,
            scenario_code=r.scenario_code,
            is_mock=r.is_mock,
            heart_rate=r.heart_rate,
            blood_oxygen=r.blood_oxygen,
            temperature=r.temperature,
            stress_level=r.stress_level,
            steps=r.steps,
            calories=r.calories,
            sleep_hours=r.sleep_hours,
            deep_sleep_hours=r.deep_sleep_hours,
        )
        for r in sliced
    ]
    return ok(WearableHistoryOut(scenario=active_scenario, is_mock=True, items=items))


@router.post("/ai-evaluate", response_model=ApiResponse[WearableAiReportOut])
async def evaluate_wearable(
    payload: WearableEvalRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[WearableAiReportOut]:
    """结合用户基线与近 N 天手环生理数据生成 AI 健康评估报告。"""
    profile, active_scenario = await _get_user_profile_and_scenario(
        db, current_user.id, payload.scenario
    )
    stmt = (
        select(WearableRecord)
        .where(WearableRecord.user_id == current_user.id)
        .order_by(WearableRecord.record_date.asc())
    )
    records = list((await db.execute(stmt)).scalars().all())
    if not records:
        _dev, records = await ensure_mock_session_history(
            db=db, user_id=current_user.id, scenario=active_scenario, days=max(payload.days, 30)
        )

    report = await evaluate_wearable_records(
        records=records[-payload.days :],
        profile=profile,
        scenario=active_scenario,
    )
    return ok(report)
