"""Единая точка записи аудита. Соглашение об именах: <объект>.<действие>, нижний регистр."""
from sqlalchemy.orm import Session

from app.models import AuditEvent


def write_event(
    db: Session,
    event_type: str,
    *,
    actor_id: int | None = None,
    client_id: str | None = None,
    ip: str | None = None,
    user_agent: str | None = None,
    metadata: dict | None = None,
    commit: bool = True,
) -> AuditEvent:
    """Создаёт запись аудита. НЕ передавать сюда пароли, хэши и токены.

    commit=False нужен мутациям: бизнес-изменение и запись аудита должны
    попасть в БД одной транзакцией.
    """
    event = AuditEvent(
        event_type=event_type,
        actor_id=actor_id,
        client_id=client_id,
        ip=ip,
        user_agent=user_agent[:512] if user_agent else None,
        metadata_json=metadata,
    )
    db.add(event)
    if commit:
        db.commit()
    else:
        db.flush()
    return event
