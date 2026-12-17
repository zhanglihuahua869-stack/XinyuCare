import math
import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import PatientProfile
from app.models.wearable import WearableDevice, WearableRecord
from app.schemas.wearable import ScenarioCode, ScenarioOption, WearableRealtimePoint

# 预设三套剧本生理基线参数，避免纯随机跳变失真
SCENARIO_SPECS: dict[ScenarioCode, dict] = {
    "normal": {
        "name": "日常健康态",
        "description": "作息规律、心率平稳、HRV 恢复良好、深睡占比正常",
        "virtual_device_name": "SimBand Pro（正常演示设备）",
        "virtual_model": "SimBand-Pro-G2",
        "tag_type": "success",
        "hr_base": 70,
        "hr_amp": 6,
        "spo2_base": 98,
        "temp_base": 36.5,
        "stress_base": 32,
        "steps_base": 8200,
        "sleep_base": 7.6,
        "deep_ratio": 0.25,
    },
    "anxiety": {
        "name": "职场焦虑高压",
        "description": "交感神经偏兴奋，静息心率上浮、HRV 压力指数持续偏高、入睡延迟",
        "virtual_device_name": "SimBand Pro（高压演示设备）",
        "virtual_model": "SimBand-Pro-G2",
        "tag_type": "warning",
        "hr_base": 88,
        "hr_amp": 9,
        "spo2_base": 97,
        "temp_base": 36.8,
        "stress_base": 72,
        "steps_base": 5400,
        "sleep_base": 5.8,
        "deep_ratio": 0.16,
    },
    "insomnia": {
        "name": "失眠抑郁倾向",
        "description": "睡眠时长严重不足、深睡片段化、日间活动步数与活力显著下降",
        "virtual_device_name": "SimBand Pro（低活力演示设备）",
        "virtual_model": "SimBand-Pro-G2",
        "tag_type": "danger",
        "hr_base": 79,
        "hr_amp": 7,
        "spo2_base": 96,
        "temp_base": 36.3,
        "stress_base": 64,
        "steps_base": 2600,
        "sleep_base": 4.9,
        "deep_ratio": 0.12,
    },
}


@dataclass
class _RealtimeStreamState:
    """保存用户最近一次采样值以实现平滑随机游走。"""

    heart_rate: float
    blood_oxygen: float
    temperature: float
    stress_level: float
    steps: int


_USER_REALTIME_CACHE: dict[tuple[int, ScenarioCode], _RealtimeStreamState] = {}


def list_scenarios() -> list[ScenarioOption]:
    """返回所有可用的手环模拟剧本配置。"""
    return [
        ScenarioOption(
            code=code,
            name=spec["name"],
            description=spec["description"],
            virtual_device_name=spec["virtual_device_name"],
            virtual_model=spec["virtual_model"],
            tag_type=spec["tag_type"],
        )
        for code, spec in SCENARIO_SPECS.items()
    ]


def _clamp(value: float, low: float, high: float) -> float:
    """将数值限制在合理生理区间内。"""
    return max(low, min(high, value))


def _evaluate_warning_flags(
    heart_rate: int, blood_oxygen: int, stress: int, sleep_h: float
) -> list[str]:
    """根据通用生理参考区间生成提示标签（非临床诊断）。"""
    flags: list[str] = []
    if heart_rate >= 95:
        flags.append("心率偏高提示")
    if blood_oxygen <= 94:
        flags.append("血氧偏低提示")
    if stress >= 65:
        flags.append("压力指数偏高")
    if sleep_h < 6.0:
        flags.append("近期睡眠不足")
    return flags


def generate_smooth_realtime_point(
    user_id: int,
    scenario: ScenarioCode,
    rng: random.Random | None = None,
) -> WearableRealtimePoint:
    """
    基于上一帧状态执行均值回归平滑随机游走，生成拟真手环采样点。
    :param user_id: 用户 ID
    :param scenario: 当前演示剧本编码
    :param rng: 可选随机数生成器（便于单元测试复现）
    """
    spec = SCENARIO_SPECS[scenario]
    r = rng or random.Random()
    now = datetime.now(UTC)
    cache_key = (user_id, scenario)
    state = _USER_REALTIME_CACHE.get(cache_key)

    if state is None:
        state = _RealtimeStreamState(
            heart_rate=float(spec["hr_base"]),
            blood_oxygen=float(spec["spo2_base"]),
            temperature=float(spec["temp_base"]),
            stress_level=float(spec["stress_base"]),
            steps=int(spec["steps_base"] * 0.65),
        )

    # 均值回归公式：向基线拉回 25% + 小幅平滑扰动，避免剧烈跳变
    circadian_offset = math.sin(now.minute / 60.0 * math.pi * 2) * 1.5
    hr_next = (
        state.heart_rate
        + 0.25 * (spec["hr_base"] + circadian_offset - state.heart_rate)
        + r.uniform(-2.2, 2.2)
    )
    spo2_next = (
        state.blood_oxygen + 0.35 * (spec["spo2_base"] - state.blood_oxygen) + r.uniform(-0.6, 0.6)
    )
    temp_next = (
        state.temperature + 0.3 * (spec["temp_base"] - state.temperature) + r.uniform(-0.08, 0.08)
    )
    stress_next = (
        state.stress_level
        + 0.25 * (spec["stress_base"] - state.stress_level)
        + r.uniform(-2.5, 2.5)
    )

    state.heart_rate = _clamp(hr_next, 50.0, 135.0)
    state.blood_oxygen = _clamp(spo2_next, 91.0, 100.0)
    state.temperature = _clamp(temp_next, 35.8, 37.6)
    state.stress_level = _clamp(stress_next, 10.0, 95.0)
    state.steps = min(25000, state.steps + r.randint(2, 18))
    _USER_REALTIME_CACHE[cache_key] = state

    hr_int = round(state.heart_rate)
    spo2_int = round(state.blood_oxygen)
    stress_int = round(state.stress_level)
    temp_val = round(state.temperature, 1)
    sleep_val = round(_clamp(spec["sleep_base"] + r.uniform(-0.3, 0.3), 3.5, 9.5), 1)
    deep_val = round(sleep_val * spec["deep_ratio"], 1)

    return WearableRealtimePoint(
        timestamp=now,
        scenario=scenario,
        source_type="mock",
        device_name=spec["virtual_device_name"],
        is_mock=True,
        heart_rate=hr_int,
        blood_oxygen=spo2_int,
        temperature=temp_val,
        stress_level=stress_int,
        steps=state.steps,
        calories=round(state.steps * 0.042),
        sleep_hours=sleep_val,
        deep_sleep_hours=deep_val,
        warning_flags=_evaluate_warning_flags(hr_int, spo2_int, stress_int, sleep_val),
    )


async def ensure_mock_session_history(
    db: AsyncSession,
    user_id: int,
    scenario: ScenarioCode,
    days: int = 30,
) -> tuple[WearableDevice, list[WearableRecord]]:
    """
    切换演示剧本：更新用户档案剧本，重建指定天数的 is_mock=True 历史体征曲线。
    绝不修改或删除任何 is_mock=False 的真实设备数据。
    """
    spec = SCENARIO_SPECS[scenario]

    # 更新用户当前激活剧本
    profile_res = await db.execute(select(PatientProfile).where(PatientProfile.user_id == user_id))
    profile = profile_res.scalar_one_or_none()
    if profile is not None:
        profile.active_mock_scenario = scenario

    # 确保存在该用户的虚拟演示设备记录
    dev_res = await db.execute(
        select(WearableDevice).where(
            WearableDevice.user_id == user_id,
            WearableDevice.is_mock.is_(True),
        )
    )
    device = dev_res.scalar_one_or_none()
    if device is None:
        device = WearableDevice(
            user_id=user_id,
            source_type="mock",
            device_name=spec["virtual_device_name"],
            manufacturer="XinyuSim",
            model_num=spec["virtual_model"],
            device_unique_id=f"mock-band-{user_id}",
            is_primary=True,
            is_mock=True,
        )
        db.add(device)
        await db.flush()
    else:
        device.device_name = spec["virtual_device_name"]
        device.last_synced_at = datetime.now(UTC)

    # 仅清除旧的模拟记录，保留真实设备数据
    await db.execute(
        delete(WearableRecord).where(
            WearableRecord.user_id == user_id,
            WearableRecord.is_mock.is_(True),
        )
    )

    # 按周期曲线 + 渐进演化生成拟真多日记录
    today = date.today()
    rng = random.Random(f"{user_id}-{scenario}-{today.isoformat()}")
    records: list[WearableRecord] = []
    for offset in range(days - 1, -1, -1):
        rec_date = today - timedelta(days=offset)
        progress = (days - offset) / max(days, 1)
        # 焦虑/失眠剧本随最近几天轻微加重趋势，正常剧本维持微幅周期波动
        trend_factor = (progress - 0.5) * (6.0 if scenario != "normal" else 1.5)
        wave = math.sin(offset / 3.5) * 2.5

        hr = round(
            _clamp(spec["hr_base"] + trend_factor * 0.7 + wave + rng.uniform(-2, 2), 55, 118)
        )
        spo2 = round(_clamp(spec["spo2_base"] + rng.uniform(-1, 1), 93, 100))
        temp = round(_clamp(spec["temp_base"] + rng.uniform(-0.15, 0.15), 36.0, 37.3), 1)
        stress = round(
            _clamp(
                spec["stress_base"] + trend_factor * 1.4 + wave * 1.5 + rng.uniform(-4, 4), 15, 92
            )
        )
        steps = round(_clamp(spec["steps_base"] + rng.uniform(-1500, 1800), 1200, 16000))
        sleep_h = round(
            _clamp(spec["sleep_base"] - trend_factor * 0.06 + rng.uniform(-0.5, 0.5), 3.8, 9.2), 1
        )
        deep_h = round(_clamp(sleep_h * spec["deep_ratio"] + rng.uniform(-0.15, 0.15), 0.4, 3.0), 1)

        record = WearableRecord(
            user_id=user_id,
            device_id=device.id,
            record_date=rec_date,
            source_type="mock",
            scenario_code=scenario,
            is_mock=True,
            heart_rate=hr,
            blood_oxygen=spo2,
            temperature=temp,
            stress_level=stress,
            steps=steps,
            calories=round(steps * 0.042),
            sleep_hours=sleep_h,
            deep_sleep_hours=deep_h,
        )
        db.add(record)
        records.append(record)

    await db.commit()
    # 重置实时流状态，使实时曲线与新剧本基线无缝衔接
    _USER_REALTIME_CACHE.pop((user_id, scenario), None)
    return device, records
