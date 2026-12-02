from typing import Optional
from typing import Annotated

from fastapi import HTTPException, Depends, APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.schemas import (
    QuestionCreate,
    QuestionResponse,
)
from app.models import User

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question_endpoint(
    question_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuestionResponse:
    # crud сам выбросит QuestionNotFoundError → обработчик вернёт 404
    return await crud.get_question(db, question_id)


@router.get("", response_model=list[QuestionResponse])
async def get_questions_endpoint(
    db: Annotated[AsyncSession, Depends(get_db)],
    topic: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
) -> list[QuestionResponse]:
    """
        Получить список вопросов с фильтрацией и пагинацией.
        
        Args:
            db: Сессия БД.
            topic: Фильтр по теме (опционально).
            skip: Сколько записей пропустить.
            limit: Максимум записей.
        
        Returns:
            Список вопросов.
    """
    return await crud.get_questions(db, topic=topic, skip=skip, limit=limit)


@router.post("", response_model=QuestionResponse, 
             status_code=201, dependencies=[Depends(get_current_user)])
async def create_question_endpoint(
    question: QuestionCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    # current_user: Annotated[User, Depends(get_current_user)],
) -> QuestionResponse:
    """Создать вопрос. Только для авторизованных."""
    return await crud.create_question(db, question)


@router.delete(
    "/{question_id}",
    status_code=204,
    dependencies=[Depends(require_role("admin"))],
)
async def delete_question_endpoint(
    question_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Удалить вопрос. Только для админов."""
    await crud.delete_question(db, question_id)

