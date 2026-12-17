import pytest


@pytest.mark.asyncio
async def test_register_login_and_me_flow(test_client) -> None:
    """验证注册、重复用户名拦截、登录与个人信息获取全流程。"""
    client, _ = test_client

    reg_resp = await client.post(
        "/api/auth/register",
        json={"username": "alice_01", "password": "secret123", "display_name": "爱丽丝"},
    )
    assert reg_resp.status_code == 200
    reg_body = reg_resp.json()
    assert reg_body["code"] == 0
    assert reg_body["data"]["user"]["username"] == "alice_01"
    token = reg_body["data"]["access_token"]

    # 重复用户名应返回 409
    dup_resp = await client.post(
        "/api/auth/register",
        json={"username": "alice_01", "password": "secret123", "display_name": "重名"},
    )
    assert dup_resp.status_code == 409

    # 错误密码应被拦截
    bad_login = await client.post(
        "/api/auth/login",
        json={"username": "alice_01", "password": "wrong_password"},
    )
    assert bad_login.status_code == 401

    # 正常登录与 /me 查询
    login_resp = await client.post(
        "/api/auth/login",
        json={"username": "alice_01", "password": "secret123"},
    )
    assert login_resp.status_code == 200

    me_resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["data"]["profile"]["active_mock_scenario"] == "normal"


@pytest.mark.asyncio
async def test_unauthorized_access_rejected(test_client) -> None:
    """未携带有效 Token 时应拒绝访问受保护接口。"""
    client, _ = test_client
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401

    bad_token_resp = await client.get(
        "/api/system/ai-status", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert bad_token_resp.status_code == 401
