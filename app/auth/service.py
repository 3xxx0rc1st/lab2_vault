"""Бизнес-логика регистрации и логина. Используется и REST, и GraphQL — без дублирования."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import write_event
from app.core.jwt import create_access_token
from app.core.passwords import hash_password, validate_policy, verify_password
from app.models import User


class EmailTakenError(ValueError):
    pass


class InvalidCredentialsError(ValueError):
    pass


# Хэш-заглушка: при неизвестном email всё равно считаем Argon2, чтобы по времени
# ответа нельзя было отличить «нет такого пользователя» от «неверный пароль».
_DUMMY_HASH: str | None = None


def _dummy_hash() -> str:
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("dummy-password-for-timing")
    return _DUMMY_HASH


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(
    db: Session, email: str, password: str, *, ip: str | None = None, user_agent: str | None = None
) -> tuple[User, str]:
    email = normalize_email(email)
    validate_policy(password, [email])  # WeakPasswordError пробрасывается наверх

    if db.scalar(select(User).where(User.email == email)):
        raise EmailTakenError("Email is already registered")

    user = User(email=email, hashed_password=hash_password(password))
    db.add(user)
    try:
        db.flush()  # получаем id и ловим гонку по уникальному email
    except IntegrityError as exc:
        db.rollback()
        raise EmailTakenError("Email is already registered") from exc

    write_event(
        db, "user.created", actor_id=user.id, ip=ip, user_agent=user_agent,
        metadata={"email": email}, commit=False,
    )
    db.commit()  # один коммит: пользователь + аудит
    return user, create_access_token(str(user.id))


def login_user(
    db: Session, email: str, password: str, *, ip: str | None = None, user_agent: str | None = None
) -> tuple[User, str]:
    email = normalize_email(email)
    user = db.scalar(select(User).where(User.email == email))

    ok = verify_password(password, user.hashed_password if user else _dummy_hash())
    if user is None or not ok or not user.is_active:
        # В metadata только email, никогда не пароль
        write_event(db, "user.login.failure", ip=ip, user_agent=user_agent, metadata={"email": email})
        raise InvalidCredentialsError("Invalid credentials")

    write_event(db, "user.login.success", actor_id=user.id, ip=ip, user_agent=user_agent)
    return user, create_access_token(str(user.id))
