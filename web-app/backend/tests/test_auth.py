import uuid


async def test_register_returns_created_user(client):
    email = f"new_{uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "name": "Alice"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == email
    assert body["name"] == "Alice"
    assert "password_hash" not in body


async def test_register_duplicate_email_conflicts(client):
    email = f"dup_{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "password": "password123", "name": "Bob"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


async def test_login_success_returns_token(client):
    email = f"login_{uuid.uuid4().hex[:8]}@example.com"
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "name": "Carol"},
    )
    resp = await client.post(
        "/api/auth/login", json={"email": email, "password": "password123"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"


async def test_login_wrong_password_unauthorized(client):
    email = f"wrong_{uuid.uuid4().hex[:8]}@example.com"
    await client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "name": "Dave"},
    )
    resp = await client.post(
        "/api/auth/login", json={"email": email, "password": "wrongpassword"}
    )
    assert resp.status_code == 401


async def test_me_requires_authentication(client):
    resp = await client.get("/api/users/me")
    assert resp.status_code in (401, 403)


async def test_me_returns_current_user(auth_client):
    resp = await auth_client.get("/api/users/me")
    assert resp.status_code == 200
    assert "@example.com" in resp.json()["email"]
