import json
from types import SimpleNamespace

import pytest
from openai import OpenAIError

from app.ai.gateway import AIGateway, extract_json_object
from app.core.security import mask_secret


def test_extract_json_object_variants() -> None:
    """验证大模型带代码块包裹或前后缀文本时的 JSON 容错提取。"""
    fenced = '好的，分析如下：\n```json\n{"overall_score": 82, "risk_level": "low"}\n```'
    assert extract_json_object(fenced)["overall_score"] == 82

    raw_with_prefix = '结果：{"overall_score": 65, "risk_level": "moderate"} 完毕'
    assert extract_json_object(raw_with_prefix)["risk_level"] == "moderate"

    with pytest.raises((ValueError, json.JSONDecodeError)):
        extract_json_object("无法解析为 JSON 的纯文本")

    with pytest.raises(ValueError):
        extract_json_object("[1, 2, 3]")


def test_mask_secret_and_ai_status_desensitization() -> None:
    """验证密钥脱敏函数及 AI 网关默认降级行为。"""
    assert mask_secret("") == ""
    assert mask_secret("short") == "***"
    assert mask_secret("sk-1234567890abcdef") == "sk-1****cdef"

    gateway = AIGateway()
    assert gateway.should_use_mock("chat") is True


@pytest.mark.asyncio
async def test_gateway_real_call_and_error_handling(monkeypatch) -> None:
    """验证 AIGateway 在关闭 Mock 开关时的上游调用与异常捕获。"""
    gateway = AIGateway()
    monkeypatch.setattr(gateway.settings, "AI_MOCK_MODE", False)
    monkeypatch.setattr(gateway.settings, "LLM_CHAT_API_KEY", "sk-test-key-123456")
    assert gateway.should_use_mock("chat") is False

    async def _fake_create(**_kwargs):
        msg = SimpleNamespace(content='{"overall_score": 88, "risk_level": "low"}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_fake_create))
    )
    monkeypatch.setattr(gateway, "_build_client", lambda _slot: fake_client)
    data, model_name = await gateway.chat_json("sys", "user")
    assert data["overall_score"] == 88
    assert model_name == gateway.get_slot("chat").model

    async def _failing_create(**_kwargs):
        raise OpenAIError("upstream timeout")

    failing_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_failing_create))
    )
    monkeypatch.setattr(gateway, "_build_client", lambda _slot: failing_client)
    with pytest.raises(OpenAIError):
        await gateway.chat_json("sys", "user")


@pytest.mark.asyncio
async def test_system_health_validation_and_ai_status(test_client) -> None:
    """验证系统健康探针、参数校验异常包装及 AI 槽位状态接口。"""
    client, _ = test_client
    health = await client.get("/api/system/health")
    assert health.status_code == 200
    assert health.json()["data"]["status"] == "healthy"

    # 触发 Pydantic 参数校验错误包装
    bad_reg = await client.post(
        "/api/auth/register",
        json={"username": "ab", "password": "1", "display_name": ""},
    )
    assert bad_reg.status_code == 422
    assert bad_reg.json()["code"] == 4220

    reg = await client.post(
        "/api/auth/register",
        json={"username": "sys_viewer", "password": "password123", "display_name": "观察者"},
    )
    token = reg.json()["data"]["access_token"]
    ai_resp = await client.get(
        "/api/system/ai-status", headers={"Authorization": f"Bearer {token}"}
    )
    assert ai_resp.status_code == 200
    slots = ai_resp.json()["data"]["slots"]
    assert {s["slot"] for s in slots} == {"chat", "vision", "asr", "embedding"}
