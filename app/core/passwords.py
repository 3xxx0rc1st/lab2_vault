"""Argon2id + pepper + политика стойкости (zxcvbn)."""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from zxcvbn import zxcvbn

from app.config import settings

# Параметры по рекомендации OWASP (один из допустимых наборов): m=19 MiB, t=2, p=1.
_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)

MIN_ZXCVBN_SCORE = 3


class WeakPasswordError(ValueError):
    """Пароль не прошёл политику."""


def _peppered(password: str) -> str:
    # Pepper лежит в .env, а не в БД: дамп базы сам по себе не даёт подобрать пароль.
    return password + settings.password_pepper


def hash_password(password: str) -> str:
    return _hasher.hash(_peppered(password))


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, _peppered(password))
    except (VerifyMismatchError, InvalidHashError):
        return False


def validate_policy(password: str, user_inputs: list[str] | None = None) -> None:
    """Бросает WeakPasswordError, если пароль не соответствует политике."""
    if len(password) < settings.password_min_length:
        raise WeakPasswordError(
            f"Password must be at least {settings.password_min_length} characters long"
        )

    inputs = list(user_inputs or [])
    # Добавляем локальную часть email, чтобы пароль вида "alice2024" не проходил для alice@...
    inputs += [i.split("@")[0] for i in inputs if "@" in i]

    result = zxcvbn(password, user_inputs=inputs)
    if result["score"] < MIN_ZXCVBN_SCORE:
        hint = result["feedback"].get("warning") or "Choose a less predictable password"
        raise WeakPasswordError(f"Password is too weak: {hint}")
