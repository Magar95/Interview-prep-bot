class AppError(Exception):
    """Базовое исключение приложения."""

    status_code: int = 400
    code: str = "APP_ERROR"

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)


class QuestionNotFoundError(AppError):
    """Вопрос не найден."""

    status_code = 404
    code = "QUESTION_NOT_FOUND"

    def __init__(self, question_id: int):
        super().__init__(f"Question with id={question_id} not found")
        self.question_id = question_id


class UserAlreadyExistsError(AppError):
    """Пользователь уже существует."""

    status_code = 409
    code = "USER_ALREADY_EXISTS"

    def __init__(self, field: str, value: str):
        super().__init__(f"User with {field}='{value}' already exists")
        self.field = field


class InvalidCredentialsError(AppError):
    """Неверные учётные данные."""

    status_code = 401
    code = "INVALID_CREDENTIALS"

    def __init__(self):
        super().__init__("Invalid username or password")


class AIServiceError(AppError):
    """Ошибка AI-сервиса."""

    status_code = 503
    code = "AI_SERVICE_ERROR"

    def __init__(self, detail: str):
        super().__init__(f"AI service unavailable: {detail}")
