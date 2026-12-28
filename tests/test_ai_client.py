import json
from unittest.mock import AsyncMock, patch

import pytest

from app.services.ai_client import AIClient
from app.exceptions import AIServiceError


async def test_evaluate_empty_question_raises():
    """Пустой вопрос — AIServiceError."""
    client = AIClient()
    with pytest.raises(AIServiceError):
        await client.evaluate_answer("", "some answer")


async def test_evaluate_empty_answer_raises():
    """Пустой ответ — AIServiceError."""
    client = AIClient()
    with pytest.raises(AIServiceError):
        await client.evaluate_answer("What is GIL?", "")


async def test_evaluate_caches_result(test_redis):
    """Первый запрос — MISS, второй — HIT (из кэша)."""
    client = AIClient()
    client.api_key = "fake-key"  # чтобы не упало на проверке ключа

    expected_result = {
        "score": 8,
        "feedback": "Good answer",
        "strengths": ["clear"],
        "improvements": ["add example"],
    }
    
    fake_response = {"choices": [{"message": {"content": json.dumps(expected_result)}}]}

    # Мокаем HTTP-вызов к Groq
    with patch.object(client, "_call_groq", new=AsyncMock(return_value=fake_response)):
        # Первый запрос — идёт в «Groq»
        result1 = await client.evaluate_answer(
            "What is GIL?",
            "GIL is a lock",
            redis=test_redis,
        )
        assert result1 == expected_result

        # Второй запрос — должен взять из кэша (Groq не вызывается)
        result2 = await client.evaluate_answer(
            "What is GIL?",
            "GIL is a lock",
            redis=test_redis,
        )
        assert result2 == expected_result

        # Проверяем, что Groq вызван только ОДИН раз
        assert client._call_groq.call_count == 1
