from httpx import AsyncClient


async def test_register_success(client: AsyncClient):
    """Успешная регистрация."""
    response = await client.post("/auth/register", json={
        "username": "newuser",
        "email": "newuser@test.com",
        "password": "password123",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "newuser"
    assert "id" in data
    assert "password" not in data  # пароль не должен возвращаться


async def test_register_duplicate_username(client: AsyncClient):
    """Дубликат username — 409."""
    payload = {
        "username": "ghost",
        "email": "dup1@test.com",
        "password": "password123",
    }
    await client.post("/auth/register", json=payload)

    payload["email"] = "dup2@test.com"
    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 409


async def test_login_success(client: AsyncClient):
    """Успешный логин — возвращает токен."""
    await client.post("/auth/register", json={
        "username": "loginuser",
        "email": "login@test.com",
        "password": "password123",
    })

    response = await client.post("/auth/login", data={
        "username": "loginuser",
        "password": "password123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    """Неверный пароль — 401."""
    await client.post("/auth/register", json={
        "username": "wrongpass",
        "email": "wrong@test.com",
        "password": "password123",
    })

    response = await client.post("/auth/login", data={
        "username": "wrongpass",
        "password": "wrongpassword",
    })
    assert response.status_code == 401


async def test_me_requires_auth(client: AsyncClient):
    """`/me` без токена — 401."""
    response = await client.get("/me")
    assert response.status_code == 401
