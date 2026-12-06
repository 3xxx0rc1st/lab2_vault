from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.auth.router import router as auth_router
from app.config import settings
from app.graphql.schema import graphql_app

app = FastAPI(title=settings.app_name)

app.include_router(auth_router)
# GraphQL (GraphiQL-эксплорер по GET). Из-за mount адрес со слэшем: /graphql/
app.mount("/graphql", graphql_app)
# Мини-админка
app.mount("/admin", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="admin")
