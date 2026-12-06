"""Сборка исполняемой схемы и ASGI-приложения Ariadne."""
from pathlib import Path

from ariadne import load_schema_from_path, make_executable_schema, snake_case_fallback_resolvers
from ariadne.asgi import GraphQL
from ariadne.asgi.handlers import GraphQLHTTPHandler

from app.config import settings
from app.graphql.context import CloseSessionExtension, get_context_value
from app.graphql.directives import IsAdminDirective, IsAuthenticatedDirective
from app.graphql.resolvers import audit_event, datetime_scalar, json_scalar, mutation, query

type_defs = load_schema_from_path(str(Path(__file__).with_name("schema.graphql")))

schema = make_executable_schema(
    type_defs,
    query,
    mutation,
    audit_event,
    datetime_scalar,
    json_scalar,
    snake_case_fallback_resolvers,  # createdAt -> obj.created_at и т.д.
    directives={"isAuthenticated": IsAuthenticatedDirective, "isAdmin": IsAdminDirective},
)

graphql_app = GraphQL(
    schema,
    context_value=get_context_value,
    http_handler=GraphQLHTTPHandler(extensions=[CloseSessionExtension]),
    debug=settings.environment == "development",  # трейсбеки наружу только в dev
)
