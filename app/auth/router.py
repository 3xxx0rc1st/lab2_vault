"""REST-эндпоинты /auth/* — инфраструктурный слой (регистрация, логин, /me)."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.schemas import Credentials, MeResponse, TokenResponse
from app.auth.service import EmailTakenError, InvalidCredentialsError, login_user, register_user
from app.core.deps import get_current_user
from app.core.passwords import WeakPasswordError
from app.db.session import get_db
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_meta(request: Request) -> dict:
    return {
        "ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(data: Credentials, request: Request, db: Session = Depends(get_db)):
    try:
        _, token = register_user(db, data.email, data.password, **_client_meta(request))
    except WeakPasswordError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    except EmailTakenError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(data: Credentials, request: Request, db: Session = Depends(get_db)):
    try:
        _, token = login_user(db, data.email, data.password, **_client_meta(request))
    except InvalidCredentialsError as exc:
        # Нейтральное сообщение: не раскрываем, что именно неверно
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials") from exc
    return TokenResponse(access_token=token)


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)):
    return MeResponse(id=user.id, email=user.email, is_admin=user.is_admin)
