import logging
from typing import Annotated

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.dependencies import get_current_user

from app.routers.auth import router as auth_router
from app.routers.answers import router as answers_router
from app.routers.questions import router as questions_router
from app.models import User
from app.middleware import log_requests
from app.error_handlers import register_error_handlers
from app.logging_config import setup_logging


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Настраиваем логирование ПЕРЕД созданием app
setup_logging()

app = FastAPI(
    title="Interview Prep Bot",
    description="AI помощник для подготовки к техническим собеседованиям",
    version="0.1.0",
)

register_error_handlers(app)

app.middleware("http")(log_requests)

# Настраиваем CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React dev
        "http://localhost:5173",  # Vite dev
        "http://localhost:8080",  # альтернативный порт
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time"],  # чтобы фронтенд видел заголовок
)

app.include_router(auth_router)
app.include_router(questions_router)
app.include_router(answers_router)


@app.get("/me")
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    """
    Защищённая ручка: возвращает текущего пользователя.
    """
    return current_user
