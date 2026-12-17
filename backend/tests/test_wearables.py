import random
from datetime import date

import pytest
from openai import OpenAIError
from sqlalchemy import select

from app.ai.gateway import AIGateway
from app.models.wearable import WearableRecord
from app.services.wearable_simulator import generate_smooth_realtime_point


async def _register_and_get_token(client) -> tuple[str, int]:
    """辅助函数：注册测试用户并返回 Token 与用户 ID。"""
    resp = await client.post(
        "/api/auth/register",
        json={"username": "band_tester", "password": "password123", "display_name": "测试者"},
    )
    data = resp.json()["data"]
    return data["access_token"], data["user"]["id"]


def test_realtime_smooth_random_walk_bounds() -> None:
    """验证实时模拟采样器生成的生理波动平滑且不越界。"""
    rng = random.Random(42)
    points = [generate_smooth_realtime_point(999, "anxiety", rng=rng) for _ in range(15)]
    for i, pt in enumerate(points):
        assert 50 <= pt.heart_rate <= 135
        assert 91 <= pt.blood_oxygen <= 100
        assert 10 <= pt.stress_level <= 95
        assert pt.is_mock is True
        if i > 0:
            assert abs(pt.heart_rate - points[i - 1].heart_rate) <= 12


@pytest.mark.asyncio
async def test_wearable_scenarios_mock_isolation_and_evaluation(test_client) -> None:
    """验证剧本切换、自动历史初始化、真实数据隔离以及多剧本 AI 评估输出。"""
    client, session_factory = test_client
    token, user_id = await _register_and_get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 首次无记录直接拉取历史应自动按 normal 剧本初始化
    init_hist = await client.get("/api/wearables/history?days=7", headers=headers)
    assert init_hist.status_code == 200
    assert len(init_hist.json()["data"]["items"]) == 7

    # 预先写入一条真实设备记录，验证切换剧本绝不会误删真实记录
    async with session_factory() as db:
        db.add(
            WearableRecord(
                user_id=user_id,
                record_date=date.today(),
                source_type="huawei",
                scenario_code=None,
                is_mock=False,
                heart_rate=66,
                blood_oxygen=99,
                temperature=36.5,
                stress_level=28,
                steps=9000,
                calories=360,
                sleep_hours=7.8,
                deep_sleep_hours=2.1,
            )
        )
        await db.commit()

    # 获取剧本列表
    sc_resp = await client.get("/api/wearables/scenarios", headers=headers)
    assert sc_resp.status_code == 200
    assert len(sc_resp.json()["data"]) == 3

    # 切换至焦虑与失眠剧本，分别验证评估结果与实时数据
    for scenario in ("normal", "anxiety", "insomnia"):
        switch_resp = await client.post(
            "/api/wearables/mock-session",
            json={"scenario": scenario, "days": 14},
            headers=headers,
        )
        assert switch_resp.status_code == 200
        assert len(switch_resp.json()["data"]["items"]) == 14

        rt_resp = await client.get("/api/wearables/realtime", headers=headers)
        assert rt_resp.status_code == 200
        assert rt_resp.json()["data"]["scenario"] == scenario

        eval_resp = await client.post(
            "/api/wearables/ai-evaluate",
            json={"days": 7, "scenario": scenario},
            headers=headers,
        )
        assert eval_resp.status_code == 200
        report = eval_resp.json()["data"]
        assert report["is_mock_data"] is True
        assert len(report["dimensions"]) == 4
        assert "免责声明" in report["disclaimer"]

    # 校验预置的真实设备数据未被清除
    async with session_factory() as db:
        real_rows = (
            (
                await db.execute(
                    select(WearableRecord).where(
                        WearableRecord.user_id == user_id, WearableRecord.is_mock.is_(False)
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(real_rows) == 1
        assert real_rows[0].source_type == "huawei"


@pytest.mark.asyncio
async def test_wearable_ai_eval_real_and_fallback(test_client, monkeypatch) -> None:
    """验证关闭 Mock 开关时调用大模型成功返回与异常自动降级路径。"""
    client, _ = test_client
    token, _ = await _register_and_get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    monkeypatch.setattr(AIGateway, "should_use_mock", lambda _self, _slot: False)

    async def _fake_chat_json(_self, **_kwargs):
        return {
            "overall_score": 85,
            "risk_level": "low",
            "headline": "整体生理节律稳定",
            "summary": "心率、睡眠与压力均在正常区间内波动。",
            "dimensions": [
                {
                    "category": "心率与自主神经",
                    "status": "good",
                    "score": 85,
                    "summary": "心率平稳",
                    "recommendations": ["保持运动"],
                }
            ],
        }, "gpt-4o-mini"

    monkeypatch.setattr(AIGateway, "chat_json", _fake_chat_json)
    ok_resp = await client.post("/api/wearables/ai-evaluate", json={"days": 7}, headers=headers)
    assert ok_resp.status_code == 200
    assert ok_resp.json()["data"]["used_ai_mock_engine"] is False
    assert ok_resp.json()["data"]["model_used"] == "gpt-4o-mini"

    async def _broken_chat_json(_self, **_kwargs):
        raise OpenAIError("bad gateway")

    monkeypatch.setattr(AIGateway, "chat_json", _broken_chat_json)
    fallback_resp = await client.post(
        "/api/wearables/ai-evaluate", json={"days": 7}, headers=headers
    )
    assert fallback_resp.status_code == 200
    assert fallback_resp.json()["data"]["used_ai_mock_engine"] is True
