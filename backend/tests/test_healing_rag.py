from types import SimpleNamespace

import pytest
from openai import OpenAIError

from app.ai.gateway import AIGateway
from app.services.rag_service import split_text_chunks


def test_split_text_chunks_boundaries() -> None:
    """验证知识库切片能够保留段落结构并在超长段落时按窗口重叠切分。"""
    long_para = "心理调适技巧" * 80
    chunks = split_text_chunks(f"第一段短文。\n\n{long_para}", chunk_size=120, overlap=20)
    assert len(chunks) >= 4
    assert chunks[0] == "第一段短文。"


@pytest.mark.asyncio
async def test_healing_diaries_community_and_crisis_detection(test_client) -> None:
    """验证疗愈推荐、打卡、情绪日记 CRUD 隔离及树洞危机词提示。"""
    client, _ = test_client
    r1 = await client.post(
        "/api/auth/register",
        json={"username": "heal_u1", "password": "password123", "display_name": "小光"},
    )
    h1 = {"Authorization": f"Bearer {r1.json()['data']['access_token']}"}

    r2 = await client.post(
        "/api/auth/register",
        json={"username": "heal_u2", "password": "password123", "display_name": "路人"},
    )
    h2 = {"Authorization": f"Bearer {r2.json()['data']['access_token']}"}

    # 1. 获取疗愈课程与打卡
    contents = await client.get("/api/healing/contents", headers=h1)
    assert contents.status_code == 200
    items = contents.json()["data"]
    assert len(items) >= 4
    first_id = items[0]["id"]

    log_resp = await client.post(
        "/api/healing/logs",
        json={"content_id": first_id, "duration_minutes": 5, "mood_after_score": 4, "note": "好多了"},
        headers=h1,
    )
    assert log_resp.status_code == 200
    logs = await client.get("/api/healing/logs", headers=h1)
    assert len(logs.json()["data"]) == 1

    # 2. 情绪日记新增、分页查询与越权删除拦截
    d_resp = await client.post(
        "/api/healing/diaries",
        json={"mood_tag": "平静", "mood_score": 4, "title": "今日散步", "content": "阳光不错，焦虑感下降。"},
        headers=h1,
    )
    assert d_resp.status_code == 200
    diary_id = d_resp.json()["data"]["id"]

    # 另一位用户不能删除该日记
    forbid_del = await client.delete(f"/api/healing/diaries/{diary_id}", headers=h2)
    assert forbid_del.status_code == 404

    list_d = await client.get("/api/healing/diaries?page=1&pageSize=5", headers=h1)
    assert list_d.json()["data"]["total"] == 1
    assert (await client.delete(f"/api/healing/diaries/{diary_id}", headers=h1)).status_code == 200

    # 3. 树洞社区发帖、危机词关怀拦截、点赞与评论
    normal_post = await client.post(
        "/api/healing/community/posts",
        json={"topic_tag": "互相打气", "content": "今天按时下班去散步了，感觉不错！"},
        headers=h1,
    )
    assert normal_post.status_code == 200
    assert normal_post.json()["data"]["has_crisis_hint"] is False
    post_id = normal_post.json()["data"]["id"]

    crisis_post = await client.post(
        "/api/healing/community/posts",
        json={"topic_tag": "低谷倾诉", "content": "压力实在太大了，有点不想活了怎么办"},
        headers=h1,
    )
    assert crisis_post.status_code == 200
    assert crisis_post.json()["data"]["has_crisis_hint"] is True
    assert "400-161-9995" in crisis_post.json()["data"]["crisis_support_banner"]

    like_resp = await client.post(f"/api/healing/community/posts/{post_id}/like", headers=h2)
    assert like_resp.json()["data"]["likes_count"] == 1

    cmt_resp = await client.post(
        f"/api/healing/community/posts/{post_id}/comments",
        json={"content": "抱抱你，一步一步慢慢来！"},
        headers=h2,
    )
    assert cmt_resp.status_code == 200

    feed = await client.get("/api/healing/community/posts?page=1&pageSize=5", headers=h1)
    assert feed.json()["data"]["total"] == 2
    assert (await client.delete(f"/api/healing/community/posts/{post_id}", headers=h1)).status_code == 200


@pytest.mark.asyncio
async def test_knowledge_rag_query_and_real_embedding_fallback(test_client, monkeypatch) -> None:
    """验证 RAG 知识库种子入库、相似度召回、新增文档及大模型问答与降级。"""
    client, _ = test_client
    reg = await client.post(
        "/api/auth/register",
        json={"username": "rag_tester", "password": "password123", "display_name": "知识测评"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['data']['access_token']}"}

    docs = await client.get("/api/knowledge/documents", headers=headers)
    assert docs.status_code == 200
    assert len(docs.json()["data"]) >= 4

    # 上传新文档并防重名检验
    add_doc = await client.post(
        "/api/knowledge/documents",
        json={
            "title": "渐进式肌肉放松指南",
            "category": "躯体放松",
            "source": "内部科普",
            "content": "渐进式肌肉放松(PMR)通过先用力紧绷肌群5秒再彻底松弛15秒，缓解焦虑躯体紧绷。",
        },
        headers=headers,
    )
    assert add_doc.status_code == 200
    dup_doc = await client.post(
        "/api/knowledge/documents",
        json={
            "title": "渐进式肌肉放松指南",
            "category": "躯体放松",
            "source": "内部科普",
            "content": "重复标题应被拒绝，内容长度需满足校验要求。",
        },
        headers=headers,
    )
    assert dup_doc.status_code == 409

    # 检索 4-7-8 呼吸相关问题
    rag_resp = await client.post(
        "/api/knowledge/query",
        json={"question": "焦虑时怎么做 4-7-8 呼吸缓解心率？", "top_k": 3},
        headers=headers,
    )
    assert rag_resp.status_code == 200
    rag_data = rag_resp.json()["data"]
    assert len(rag_data["sources"]) == 3
    assert any("呼吸" in s["document_title"] for s in rag_data["sources"])

    # 验证开启真实 chat + embedding 通道与降级
    monkeypatch.setattr(AIGateway, "should_use_mock", lambda _self, _slot: False)

    async def _fake_embed(_self, texts):
        return [[0.1] * 1536 for _ in texts], "text-embedding-3-small"

    async def _fake_chat(_self, *_args, **_kwargs):
        return {"answer": "可尝试吸气4秒、屏息7秒、呼气8秒的呼吸节律。"}, "gpt-4o-mini"

    monkeypatch.setattr(AIGateway, "embed_texts", _fake_embed)
    monkeypatch.setattr(AIGateway, "chat_json", _fake_chat)

    real_rag = await client.post(
        "/api/knowledge/query",
        json={"question": "如何缓解入睡困难？", "top_k": 2},
        headers=headers,
    )
    assert real_rag.status_code == 200
    assert real_rag.json()["data"]["used_ai_mock_engine"] is False


@pytest.mark.asyncio
async def test_gateway_embed_texts_unit(monkeypatch) -> None:
    """独立验证 AIGateway.embed_texts 底层请求封装与异常抛出。"""
    gw = AIGateway()

    async def _ok_embed_api(**_kwargs):
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.2, 0.3])])

    monkeypatch.setattr(
        gw,
        "_build_client",
        lambda _s: SimpleNamespace(embeddings=SimpleNamespace(create=_ok_embed_api)),
    )
    vecs, _ = await gw.embed_texts(["hello"])
    assert vecs == [[0.2, 0.3]]

    async def _fail_embed_api(**_kwargs):
        raise OpenAIError("embed error")

    monkeypatch.setattr(
        gw,
        "_build_client",
        lambda _s: SimpleNamespace(embeddings=SimpleNamespace(create=_fail_embed_api)),
    )
    with pytest.raises(OpenAIError):
        await gw.embed_texts(["hello"])
