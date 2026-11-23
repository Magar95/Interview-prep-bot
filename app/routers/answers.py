from typing import Annotated

from fastapi import HTTPException, Depends, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.database import get_db
from app.dependencies import get_ai_client, get_current_user, require_role
from app.schemas import (
    AnswerCreate,
    UserInToken,
    EvaluationResponse,
)

from app.services.ai_client import AIClient

router = APIRouter(prefix="/questions", tags=["answers"])


# @router.get("/questions/{question_id}/answers")
# async def get_answers_endpoint(question_id: int, limit: int = 5):
#     return {"question_id": question_id, "limit": limit, "answers": []}


@router.post(
    "/{question_id}/evaluate",
    response_model=EvaluationResponse,
)
async def evaluate_user_answer_endpoint(
    question_id: int,
    answer: AnswerCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    ai_client: Annotated[AIClient, Depends(get_ai_client)],
    current_user: UserInToken = Depends(get_current_user),
) -> EvaluationResponse:
    """Принимает ответ и отправляет на оценку AI."""
    question = await crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    evaluation = await ai_client.evaluate_answer(question.text, answer.text)

    db_answer = await crud.create_answer(
        db,
        answer,
        question_id,
        current_user.id,
        evaluation,
    )

    return EvaluationResponse(answer_id=db_answer.id, evaluation=evaluation)
