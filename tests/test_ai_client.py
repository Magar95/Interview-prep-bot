import pytest
from app.services.ai_client import AIClient
from app.exceptions import AIServiceError


@pytest.mark.asyncio
async def test_evaluate_empty_question_raises():
    """Пустой вопрос должен выбрасывать AIServiceError."""
    client = AIClient()
    with pytest.raises(AIServiceError):
        await client.evaluate_answer("hjbhjb", "")
