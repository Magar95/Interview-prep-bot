import json
import logging
import asyncio
import hashlib

import httpx
from redis.asyncio import Redis

from app.exceptions import AIServiceError
from app.core.config import settings

logger = logging.getLogger("app.ai")


class AIClient:
    """Клиент для работы с Groq API (OpenAI-совместимый)."""

    def __init__(self):
        self.base_url = settings.GROQ_BASE_URL
        self.model = settings.GROQ_MODEL
        self.api_key = settings.GROQ_API_KEY

    async def evaluate_answer(
        self,
        question: str,
        user_answer: str,
        redis: Redis | None = None,
    ) -> dict:
        """
        Оценивает ответ пользователя через Groq LLM.

        Args:
            question: Текст вопроса.
            user_answer: Ответ пользователя.

        Returns:
            dict: score, feedback, strengths, improvements.

        Raises:
            AIServiceError: если LLM недоступен или вернул невалидный ответ.
        """
        if not question or not question.strip():
            raise AIServiceError("Question must not be empty")
        if not user_answer or not user_answer.strip():
            raise AIServiceError("Answer must not be empty")
        
        if not self.api_key:
            raise AIServiceError("GROQ_API_KEY is not set")

        # Кэш
        cache_key = None
        if redis:
            cache_key = self._make_cache_key(question, user_answer)
            cached = await redis.get(cache_key)
            if cached:
                logger.info(f"AI cache hit: {cache_key[:20]}...")
                return json.loads(cached)

        data = await self._call_groq(question=question, user_answer=user_answer)
        result = self._parse_response(data)

        # Сохраняем в кэш на 1 час
        if redis and cache_key:
            await redis.setex(cache_key, 3600, json.dumps(result))
            logger.info(f"AI cache set: {cache_key[:20]}...")

        return result

    async def _call_groq(self, question, user_answer):
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(question, user_answer)

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1000,
                        "response_format": {"type": "json_object"},
                    },
                )

                if response.status_code == 429:
                    raise AIServiceError("Groq rate limit exceeded. Try again later.")

                response.raise_for_status()
                return response.json()

        except httpx.TimeoutException as e:
            logger.error(f"Groq timeout: {e}")
            raise AIServiceError("LLM request timed out") from e
        except httpx.HTTPStatusError as e:
            logger.error(
                f"Groq HTTP error: {e.response.status_code} — {e.response.text[:200]}"
            )
            raise AIServiceError(f"LLM returned {e.response.status_code}") from e
        except httpx.RequestError as e:
            logger.error(f"Groq request failed: {e}")
            raise AIServiceError(f"LLM request failed: {e}") from e

    def _build_system_prompt(self) -> str:
        """System-промпт для оценки ответов."""
        return (
            "Ты — опытный технический интервьюер. "
            "Оцени ответ кандидата на вопрос по программированию. "
            "Верни ТОЛЬКО JSON без markdown и пояснений. "
            'Формат: {"score": int (1-10), "feedback": str, '
            '"strengths": list[str], "improvements": list[str]}. '
            "score: 1-3 — плохо, 4-6 — средне, 7-8 — хорошо, 9-10 — отлично. "
            "feedback: 2-3 предложения. "
            "strengths: 1-3 пункта. "
            "improvements: 1-3 пункта."
        )

    def _build_user_prompt(self, question: str, user_answer: str) -> str:
        """User-промпт с вопросом и ответом."""
        return f"Вопрос: {question}\n\nОтвет кандидата: {user_answer}"

    def _parse_response(self, data: dict) -> dict:
        """Парсит ответ Groq и валидирует структуру."""
        try:
            content = data["choices"][0]["message"]["content"]
            result = json.loads(content)
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            logger.error(f"Failed to parse Groq response: {e}")
            raise AIServiceError("LLM returned invalid JSON") from e

        # Валидация полей
        required = {"score", "feedback", "strengths", "improvements"}
        if not required.issubset(result.keys()):
            raise AIServiceError(
                f"LLM response missing fields: {required - result.keys()}"
            )

        if not isinstance(result["score"], int) or not (1 <= result["score"] <= 10):
            raise AIServiceError("LLM returned invalid score")
        print(result)
        return result

    def _make_cache_key(self, question: str, user_answer: str) -> str:
        """Детерминированный ключ кэша."""
        raw = f"{question}|{user_answer}"
        return f"ai:eval:{hashlib.sha256(raw.encode()).hexdigest()}"
