import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, username: str = "testuser"):
    """Хелпер: регистрация + логин, возвращает токен."""
    await client.post(
        "/auth/register",
        json={
            "username": username,
            "email": f"{username}@test.com",
            "password": "password123",
        },
    )
    response = await client.post(
        "/auth/login",
        data={
            "username": username,
            "password": "password123",
        },
    )
    return response.json()["access_token"]


async def test_create_question(client: AsyncClient):
    """Создание вопроса авторизованным пользователем."""
    token = await _register_and_login(client, "creator")

    response = await client.post(
        "/questions",
        json={"topic": "python", "text": "Что такое GIL?", "difficulty": 3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["topic"] == "python"
    assert data["text"] == "Что такое GIL?"
    assert "id" in data


async def test_create_question_unauthorized(client: AsyncClient):
    """Без токена — 401."""
    response = await client.post(
        "/questions",
        json={"topic": "python", "text": "Что такое GIL?", "difficulty": 3},
    )
    assert response.status_code == 401


async def test_get_questions(client: AsyncClient):
    """Получение списка вопросов."""
    response = await client.get("/questions")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


async def test_get_question_not_found(client: AsyncClient):
    """Несуществующий вопрос — 404."""
    response = await client.get("/questions/99999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "QUESTION_NOT_FOUND"


async def test_delete_question_forbidden_for_user(client: AsyncClient):
    """Обычный пользователь не может удалить вопрос — 403."""
    token = await _register_and_login(client, "regular_user")

    response = await client.delete(
        "/questions/1",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
