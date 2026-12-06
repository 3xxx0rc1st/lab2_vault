"""Резолверы Query/Mutation. Сессия и пользователь берутся из info.context."""
import uuid

from ariadne import MutationType, ObjectType, QueryType, ScalarType, convert_kwargs_to_snake_case
from graphql import GraphQLError
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.audit.service import write_event
from app.auth.service import EmailTakenError, register_user
from app.core.passwords import WeakPasswordError
from app.models import AuditEvent, OAuthClient, User

query = QueryType()
mutation = MutationType()
audit_event = ObjectType("AuditEvent")
datetime_scalar = ScalarType("DateTime")
json_scalar = ScalarType("JSON")

_email_adapter = TypeAdapter(EmailStr)
MAX_LIMIT = 200


@datetime_scalar.serializer
def serialize_datetime(value):
    return value.isoformat()


def _page(limit: int, offset: int) -> tuple[int, int]:
    return max(1, min(limit, MAX_LIMIT)), max(0, offset)


def _ctx_meta(info) -> dict:
    request = info.context["request"]
    return {
        "ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


# ---------- Queries ----------

@query.field("me")
def resolve_me(_, info):
    return info.context["user"]


@query.field("users")
@convert_kwargs_to_snake_case
def resolve_users(_, info, search=None, limit=50, offset=0):
    limit, offset = _page(limit, offset)
    stmt = select(User).order_by(User.id)
    if search:
        stmt = stmt.where(User.email.ilike(f"%{search}%"))
    return list(info.context["db"].scalars(stmt.limit(limit).offset(offset)))


@query.field("clients")
def resolve_clients(_, info):
    return list(info.context["db"].scalars(select(OAuthClient).order_by(OAuthClient.id)))


@query.field("auditEvents")
@convert_kwargs_to_snake_case
def resolve_audit_events(_, info, event_type=None, limit=50, offset=0):
    limit, offset = _page(limit, offset)
    stmt = select(AuditEvent).order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
    if event_type:
        stmt = stmt.where(AuditEvent.event_type == event_type)
    return list(info.context["db"].scalars(stmt.limit(limit).offset(offset)))


@audit_event.field("metadata")
def resolve_audit_metadata(event, _):
    # В модели поле называется metadata_json (metadata зарезервировано SQLAlchemy)
    return event.metadata_json


# ---------- Mutations ----------

@mutation.field("registerUser")
def resolve_register_user(_, info, email, password):
    try:
        email = str(_email_adapter.validate_python(email))
    except ValidationError as exc:
        raise GraphQLError("Invalid email address") from exc
    try:
        _, token = register_user(info.context["db"], email, password, **_ctx_meta(info))
    except WeakPasswordError as exc:
        raise GraphQLError(str(exc)) from exc
    except EmailTakenError as exc:
        raise GraphQLError(str(exc)) from exc
    # snake_case_fallback_resolvers ищет ключи в snake_case
    return {"access_token": token, "token_type": "bearer"}


@mutation.field("createClient")
@convert_kwargs_to_snake_case
def resolve_create_client(_, info, name, is_confidential=True):
    db, actor = info.context["db"], info.context["user"]
    name = name.strip()
    if not name:
        raise GraphQLError("Client name must not be empty")

    client = OAuthClient(
        client_id=uuid.uuid4().hex, name=name, is_confidential=is_confidential, redirect_uris=[]
    )
    db.add(client)
    db.flush()
    write_event(
        db, "client.created", actor_id=actor.id, client_id=client.client_id,
        metadata={"name": client.name}, commit=False, **_ctx_meta(info),
    )
    db.commit()  # клиент + аудит одной транзакцией
    return client


@mutation.field("disableUser")
@convert_kwargs_to_snake_case
def resolve_disable_user(_, info, user_id):
    db, actor = info.context["db"], info.context["user"]
    try:
        target = db.get(User, int(user_id))
    except ValueError:
        target = None
    if target is None:
        raise GraphQLError("User not found")
    if target.id == actor.id:
        raise GraphQLError("You cannot disable your own account")

    if target.is_active:  # идемпотентность: повторный вызов ничего не меняет и не пишет аудит
        target.is_active = False
        write_event(
            db, "user.disabled", actor_id=actor.id, metadata={"target_user_id": target.id},
            commit=False, **_ctx_meta(info),
        )
        db.commit()
    return target
