from typing import Annotated

from fastapi import HTTPException, Depends, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app import crud
from app.database import get_db
from app.dependencies import get_ai_client, get_current_user, get_redis
from app.schemas import (
    AnswerCreate,
    EvaluationResponse,
)
from app.services.ai_client import AIClient
from app.models import User

router = APIRouter(prefix="/questions", tags=["answers"])


# @router.get("/questions/{question_id}/answers")
# async def get_answers_endpoint(question_id: int, limit: int = 5):
#     return {"question_id": question_id, "limit": limit, "answers": []}


@router.post("/{question_id}/evaluate", response_model=EvaluationResponse)
async def evaluate_user_answer_endpoint(
    question_id: int,
    answer: AnswerCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    ai_client: Annotated[AIClient, Depends(get_ai_client)],
    current_user: Annotated[User, Depends(get_current_user)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> EvaluationResponse:
    """Принимает ответ пользователя и отправляет на оценку AI."""
    question = await crud.get_question(db, question_id)
    evaluation = await ai_client.evaluate_answer(
        question.text, answer.text, redis=redis,
    )
    db_answer = await crud.create_answer(
        db, answer, question_id, current_user.id, evaluation,
    )
    return EvaluationResponse(answer_id=db_answer.id, evaluation=evaluation)
