from types import SimpleNamespace

import pytest
from openai import OpenAIError

from app.ai.gateway import AIGateway
from app.core.file_validator import validate_uploaded_media
from app.core.response import ApiException
from app.services.scale_service import compute_scale_result

# 合法最小 PNG 与 WAV 二进制头，用于文件上传安全测试
_VALID_PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
_VALID_WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 24


def test_scale_scoring_accuracy_and_suicide_item_alert() -> None:
    """验证 PHQ-9 / GAD-7 计分准确性及第 9 题危机提醒。"""
    _, score, level, text = compute_scale_result("PHQ-9", [1, 1, 2, 1, 0, 1, 1, 0, 1])
    assert score == 8
    assert "轻度" in level
    assert "400-161-9995" in text

    _, s15, l15, _ = compute_scale_result("PHQ-9", [2, 2, 2, 2, 2, 2, 2, 1, 0])
    assert s15 == 15
    assert "中重度" in l15

    _, gad_score, gad_level, _ = compute_scale_result("GAD-7", [2, 2, 2, 2, 2, 2, 3])
    assert gad_score == 15
    assert "重度" in gad_level

    with pytest.raises(ApiException):
        compute_scale_result("PHQ-9", [1, 2, 3])


def test_uploaded_media_triple_validation() -> None:
    """验证上传文件三重校验能准确拦截伪造扩展名、空文件与非法 MIME。"""
    assert validate_uploaded_media("face.png", "image/png", _VALID_PNG, "image") == ".png"
    assert validate_uploaded_media("talk.wav", "audio/wav", _VALID_WAV, "audio") == ".wav"

    with pytest.raises(ApiException):
        validate_uploaded_media("", "image/png", _VALID_PNG, "image")
    with pytest.raises(ApiException):
        validate_uploaded_media("empty.png", "image/png", b"", "image")
    with pytest.raises(ApiException):
        validate_uploaded_media("face.png", "text/plain", _VALID_PNG, "image")

    # 伪造为 .png 的脚本应被魔数拦截
    with pytest.raises(ApiException) as exc_info:
        validate_uploaded_media("evil.png", "image/png", b"<script>alert(1)</script>", "image")
    assert exc_info.value.code == 4006

    with pytest.raises(ApiException):
        validate_uploaded_media("script.exe", "application/octet-stream", b"MZ", "image")


@pytest.mark.asyncio
async def test_assessment_full_multimodal_workflow(test_client) -> None:
    """验证量表、表情、HTP 绘画、语音上传及多模态融合报告与分页历史全流程。"""
    client, _ = test_client
    reg = await client.post(
        "/api/auth/register",
        json={"username": "eval_user", "password": "password123", "display_name": "测评用户"},
    )
    token = reg.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. 拉取量表模板、AI 引导对话与提交 PHQ-9
    tpl_resp = await client.get("/api/assessments/scales", headers=headers)
    assert tpl_resp.status_code == 200
    assert len(tpl_resp.json()["data"]) == 2

    chat_turn = await client.post(
        "/api/assessments/scales/chat-turn",
        json={"scale_code": "PHQ-9", "current_step": 0, "user_message": "最近经常提不起劲"},
        headers=headers,
    )
    assert chat_turn.status_code == 200
    assert chat_turn.json()["data"]["suggested_score"] == 2

    sub_resp = await client.post(
        "/api/assessments/scales/submit",
        json={"scale_code": "PHQ-9", "answers": [2, 1, 2, 2, 1, 1, 1, 0, 0]},
        headers=headers,
    )
    assert sub_resp.status_code == 200
    scale_id = sub_resp.json()["data"]["id"]
    assert sub_resp.json()["data"]["total_score"] == 10

    # 空模态发起融合应返回 400
    empty_fusion = await client.post(
        "/api/assessments/fusion",
        json={"include_wearable": True},
        headers=headers,
    )
    assert empty_fusion.status_code == 400

    # 2. 上传表情照片、HTP 绘画与语音录音
    expr_resp = await client.post(
        "/api/assessments/expression",
        files={"file": ("face.png", _VALID_PNG, "image/png")},
        headers=headers,
    )
    assert expr_resp.status_code == 200
    expr_data = expr_resp.json()["data"]

    htp_resp = await client.post(
        "/api/assessments/htp",
        files={"file": ("htp.png", _VALID_PNG, "image/png")},
        headers=headers,
    )
    assert htp_resp.status_code == 200
    htp_data = htp_resp.json()["data"]

    voice_resp = await client.post(
        "/api/assessments/voice",
        files={"file": ("voice.wav", _VALID_WAV, "audio/wav")},
        headers=headers,
    )
    assert voice_resp.status_code == 200
    voice_data = voice_resp.json()["data"]
    assert voice_data["transcript"]

    # 3. 发起多模态融合评估并验证历史分页
    fusion_resp = await client.post(
        "/api/assessments/fusion",
        json={
            "scale_record_id": scale_id,
            "expression_result": expr_data,
            "htp_result": htp_data,
            "voice_result": voice_data,
            "include_wearable": True,
        },
        headers=headers,
    )
    assert fusion_resp.status_code == 200
    report = fusion_resp.json()["data"]
    assert len(report["radar_dimensions"]) == 5
    assert "scale" in report["modalities_used"]
    assert "免责声明" in report["disclaimer"]

    hist_resp = await client.get("/api/assessments/history?page=1&pageSize=5", headers=headers)
    assert hist_resp.status_code == 200
    assert hist_resp.json()["data"]["total"] == 1
    assert len(hist_resp.json()["data"]["items"]) == 1


@pytest.mark.asyncio
async def test_multimodal_real_gateway_and_fallbacks(test_client, monkeypatch) -> None:
    """验证视觉、语音及融合服务在真实模型调用成功与异常降级下的表现。"""
    client, _ = test_client
    reg = await client.post(
        "/api/auth/register",
        json={"username": "real_ai_user", "password": "password123", "display_name": "联调者"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}

    # 1. 测试真实 gateway 路径
    monkeypatch.setattr(AIGateway, "should_use_mock", lambda _self, _slot: False)

    async def _fake_vision(_self, *_args, **_kwargs):
        return {
            "emotion_label": "平静自然",
            "valence_score": 82,
            "stress_clues": ["神态放松"],
            "summary": "面部表情自然稳定。",
        }, "gpt-4o-mini"

    async def _fake_asr(_self, *_args, **_kwargs):
        return "今天睡得不错，心情挺轻松。", "whisper-1"

    async def _fake_chat(_self, *_args, **_kwargs):
        return {
            "reply": "很高兴听到你状态不错。",
            "suggested_score": 0,
            "emotion_label": "平稳叙事",
            "valence_score": 86,
            "stress_clues": ["语调舒缓"],
            "summary": "整体情绪积极平稳。",
            "overall_score": 88,
            "risk_level": "low",
            "headline": "多模态状态平稳良好",
            "fusion_summary": "各模态均指向平稳积极状态。",
            "recommendations": ["保持当前节奏"],
        }, "gpt-4o-mini"

    monkeypatch.setattr(AIGateway, "vision_json", _fake_vision)
    monkeypatch.setattr(AIGateway, "transcribe_audio", _fake_asr)
    monkeypatch.setattr(AIGateway, "chat_json", _fake_chat)

    r_chat = await client.post(
        "/api/assessments/scales/chat-turn",
        json={"scale_code": "GAD-7", "current_step": 0, "user_message": "最近睡得很好"},
        headers=headers,
    )
    assert r_chat.status_code == 200
    assert r_chat.json()["data"]["used_ai_mock_engine"] is False

    r_expr = await client.post(
        "/api/assessments/expression",
        files={"file": ("face.png", _VALID_PNG, "image/png")},
        headers=headers,
    )
    assert r_expr.json()["data"]["used_ai_mock_engine"] is False

    r_htp = await client.post(
        "/api/assessments/htp",
        files={"file": ("htp.png", _VALID_PNG, "image/png")},
        headers=headers,
    )
    assert r_htp.json()["data"]["used_ai_mock_engine"] is False

    r_voice = await client.post(
        "/api/assessments/voice",
        files={"file": ("voice.wav", _VALID_WAV, "audio/wav")},
        headers=headers,
    )
    assert r_voice.json()["data"]["used_ai_mock_engine"] is False

    r_fusion = await client.post(
        "/api/assessments/fusion",
        json={
            "expression_result": r_expr.json()["data"],
            "htp_result": r_htp.json()["data"],
            "voice_result": r_voice.json()["data"],
            "include_wearable": False,
        },
        headers=headers,
    )
    assert r_fusion.status_code == 200
    assert r_fusion.json()["data"]["used_ai_mock_engine"] is False

    # 2. 测试上游异常时自动降级为仿真输出（不崩接口）
    async def _fail(*_args, **_kwargs):
        raise OpenAIError("mock error")

    monkeypatch.setattr(AIGateway, "vision_json", _fail)
    monkeypatch.setattr(AIGateway, "transcribe_audio", _fail)
    monkeypatch.setattr(AIGateway, "chat_json", _fail)

    assert (
        await client.post(
            "/api/assessments/scales/chat-turn",
            json={"scale_code": "PHQ-9", "current_step": 0, "user_message": "每天都很累"},
            headers=headers,
        )
    ).json()["data"]["used_ai_mock_engine"] is True

    assert (
        await client.post(
            "/api/assessments/expression",
            files={"file": ("face.png", _VALID_PNG, "image/png")},
            headers=headers,
        )
    ).json()["data"]["used_ai_mock_engine"] is True

    assert (
        await client.post(
            "/api/assessments/htp",
            files={"file": ("htp.png", _VALID_PNG, "image/png")},
            headers=headers,
        )
    ).json()["data"]["used_ai_mock_engine"] is True

    assert (
        await client.post(
            "/api/assessments/voice",
            files={"file": ("voice.wav", _VALID_WAV, "audio/wav")},
            headers=headers,
        )
    ).json()["data"]["used_ai_mock_engine"] is True

    assert (
        await client.post(
            "/api/assessments/fusion",
            json={"expression_result": r_expr.json()["data"], "include_wearable": False},
            headers=headers,
        )
    ).json()["data"]["used_ai_mock_engine"] is True


@pytest.mark.asyncio
async def test_gateway_vision_and_asr_unit(monkeypatch) -> None:
    """直接验证 AIGateway.vision_json 与 transcribe_audio 构造参数与错误抛出。"""
    gateway = AIGateway()

    async def _fake_chat_create(**_kwargs):
        msg = SimpleNamespace(content='{"emotion_label": "平静", "valence_score": 80, "summary": "ok"}')
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    async def _fake_transcribe(**_kwargs):
        return SimpleNamespace(text="测试语音文本")

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_fake_chat_create)),
        audio=SimpleNamespace(transcriptions=SimpleNamespace(create=_fake_transcribe)),
    )
    monkeypatch.setattr(gateway, "_build_client", lambda _slot: fake_client)
    v_res, _ = await gateway.vision_json("sys", "usr", _VALID_PNG, "image/png")
    assert v_res["valence_score"] == 80
    a_res, _ = await gateway.transcribe_audio(_VALID_WAV, "a.wav")
    assert a_res == "测试语音文本"

    async def _boom(**_kwargs):
        raise OpenAIError("fail")

    bad_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=_boom)),
        audio=SimpleNamespace(transcriptions=SimpleNamespace(create=_boom)),
    )
    monkeypatch.setattr(gateway, "_build_client", lambda _slot: bad_client)
    with pytest.raises(OpenAIError):
        await gateway.vision_json("sys", "usr", _VALID_PNG, "image/png")
    with pytest.raises(OpenAIError):
        await gateway.transcribe_audio(_VALID_WAV, "a.wav")
