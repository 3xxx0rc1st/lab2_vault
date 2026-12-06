# Импорт всех моделей нужен, чтобы они попали в Base.metadata (Alembic, create_all).
from app.models.audit_event import AuditEvent
from app.models.oauth_client import OAuthClient
from app.models.user import User

__all__ = ["AuditEvent", "OAuthClient", "User"]
