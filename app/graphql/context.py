"""Контекст GraphQL-запроса: сессия БД, request и текущий пользователь."""
from ariadne.types import Extension

from app.core.deps import parse_bearer, user_from_token
from app.db.session import SessionLocal


def get_context_value(request, data=None) -> dict:
    db = SessionLocal()
    user = None
    token = parse_bearer(request.headers.get("authorization"))
    if token:
        try:
            user = user_from_token(db, token)
        except ValueError:
            # Плохой токен = анонимный запрос; защищённые поля отсекут директивы
            user = None
    return {"request": request, "db": db, "user": user}


class CloseSessionExtension(Extension):
    """Закрывает сессию БД, открытую в get_context_value, когда запрос завершён."""

    def request_finished(self, context):
        db = context.get("db")
        if db is not None:
            db.close()
