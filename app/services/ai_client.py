import logging 
import asyncio

from app.exceptions import AIServiceError

logger = logging.getLogger("app.ai")


class AIClient:
    async def evaluate_answer(self, question: str, user_answer: str) -> dict:
        """
            Отправляет ответ пользователя в LLM для оценки.
        
            Args:
                question: Текст вопроса
                user_answer: Ответ пользователя
        
            Returns:
                dict: Оценка, фидбек, сильные и слабые стороны
            """
        
        logger.info(f"AI evaluate: question_len={len(question)}, answer_len={len(user_answer)}")
        
        try:
            # ... вызов LLM ...
            result = {"score": 7, "feedback": "..."}
            logger.info(f"AI success: score={result['score']}")
            return result
        except Exception as e:
            logger.error(f"AI failed: {type(e).__name__}: {e}", exc_info=True)
            raise AIServiceError(str(e)) from e