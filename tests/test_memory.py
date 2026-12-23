"""Memory encryption, CRUD, export, and sensitive-content rejection tests."""

from __future__ import annotations

from httpx import AsyncClient


async def test_memory_crud_export_and_secret_block(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    # Secret rejected
    bad = await client.post(
        "/api/v1/memory",
        headers=auth_headers,
        json={"category": "fact", "content": "My SSN is 123-45-6789"},
    )
    assert bad.status_code == 400

    # Valid memory created
    created = await client.post(
        "/api/v1/memory",
        headers=auth_headers,
        json={"category": "preference", "content": "Keep spoken replies under 2 sentences."},
    )
    assert created.status_code == 201
    mid = created.json()["id"]

    # Listed and decrypted properly
    listed = await client.get("/api/v1/memory", headers=auth_headers)
    assert listed.status_code == 200
    assert any(m["id"] == mid and "2 sentences" in m["content"] for m in listed.json())

    # Exported
    exported = await client.get("/api/v1/memory/export", headers=auth_headers)
    assert exported.status_code == 200
    assert exported.json()["count"] >= 1

    # Deleted
    deleted = await client.delete(f"/api/v1/memory/{mid}", headers=auth_headers)
    assert deleted.status_code == 204
    listed_after = await client.get("/api/v1/memory", headers=auth_headers)
    assert all(m["id"] != mid for m in listed_after.json())
