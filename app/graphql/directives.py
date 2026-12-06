"""Директивы-пермишены: защита полей на уровне SDL."""
import inspect
from functools import wraps

from ariadne import SchemaDirectiveVisitor
from graphql import GraphQLError, default_field_resolver


def _wrap(field, check):
    original = field.resolve or default_field_resolver

    @wraps(original)
    async def resolver(obj, info, **kwargs):
        check(info.context.get("user"))  # бросает GraphQLError, если доступ запрещён
        result = original(obj, info, **kwargs)
        return await result if inspect.isawaitable(result) else result

    field.resolve = resolver
    return field


def _check_authenticated(user) -> None:
    if user is None:
        raise GraphQLError("Authentication required")


def _check_admin(user) -> None:
    _check_authenticated(user)
    if not user.is_admin:
        raise GraphQLError("Admin only")


class IsAuthenticatedDirective(SchemaDirectiveVisitor):
    def visit_field_definition(self, field, object_type):
        return _wrap(field, _check_authenticated)


class IsAdminDirective(SchemaDirectiveVisitor):
    def visit_field_definition(self, field, object_type):
        return _wrap(field, _check_admin)
