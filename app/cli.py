"""Создание первого администратора: python -m app.cli create-admin you@example.org"""
import argparse
import getpass
import sys

from sqlalchemy import select

from app.audit.service import write_event
from app.auth.service import normalize_email
from app.core.passwords import WeakPasswordError, hash_password, validate_policy
from app.db.session import SessionLocal
from app.models import User


def create_admin(email: str, password: str) -> None:
    email = normalize_email(email)
    validate_policy(password, [email])
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, hashed_password=hash_password(password))
            db.add(user)
        user.is_admin = True
        user.is_active = True
        db.flush()
        write_event(db, "user.admin_granted", actor_id=user.id, metadata={"via": "cli"}, commit=False)
        db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-admin")
    p.add_argument("email")
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    try:
        create_admin(args.email, password)
    except WeakPasswordError as exc:
        sys.exit(str(exc))
    print(f"Admin {args.email} is ready")


if __name__ == "__main__":
    main()
