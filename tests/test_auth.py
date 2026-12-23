"""Authentication, profile, and authorization tests."""

from __future__ import annotations

from httpx import AsyncClient


async def test_register_login_and_me(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "Password123!", "full_name": "Sam Lee"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "user@example.com"

    dup = await client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "Password123!", "full_name": "Sam Lee"},
    )
    assert dup.status_code == 409

    bad = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Password123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["full_name"] == "Sam Lee"

    updated = await client.patch(
        "/api/v1/auth/me",
        headers=headers,
        json={"saved_profile": {"phone": "+1-555-0100"}},
    )
    assert updated.status_code == 200
    assert updated.json()["saved_profile"]["phone"] == "+1-555-0100"


async def test_protected_endpoint_requires_token(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/sessions")
    assert resp.status_code == 401
