# Vault — костяк GraphQL-сервиса с аутентификацией

Сервис управления пользователями и OAuth-клиентами.
Реализовано: слой данных, JWT-аутентификация, GraphQL API (schema-first), аудит и мини-админка.

**Стек:** FastAPI, Ariadne (schema-first GraphQL), graphql-core, SQLAlchemy 2.x, Alembic,
Argon2id (`argon2-cffi`) + pepper + `zxcvbn`, JWT HS256 (`python-jose`), `pydantic-settings`,
SQLite (dev), pytest + httpx.

## Установка

```bash
git clone git@github.com:3xxx0rc1st/lab2_vault.git && cd lab2_vault
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Настройка

```bash
cp .env.example .env
```

Заполните в `.env` значения `JWT_SECRET` и `PASSWORD_PEPPER` длинными случайными строками, например:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Пример `.env` (вымышленные значения):

```
DATABASE_URL=sqlite:///./vault.db
JWT_SECRET=replace_with_a_long_random_string
JWT_ALGORITHM=HS256
ACCESS_TOKEN_TTL_MIN=60
PASSWORD_PEPPER=replace_with_another_long_random_string
PASSWORD_MIN_LENGTH=12
ENVIRONMENT=development
APP_NAME=Vault
```

> `.env` и `*.db` в репозиторий не попадают (см. `.gitignore`). Если сменить `PASSWORD_PEPPER`
> после регистрации пользователей, их пароли перестанут проверяться.

## Запуск

```bash
alembic upgrade head                                  # применить миграции
python -m app.cli create-admin you@example.org       # первый администратор (пароль спросят в консоли)
python run.py                                         # http://127.0.0.1:8000
```

| Что                 | Адрес                          |
| ------------------- | ------------------------------ |
| REST (Swagger)      | http://127.0.0.1:8000/docs     |
| GraphQL (эксплорер) | http://127.0.0.1:8000/graphql/ |
| Админка             | http://127.0.0.1:8000/admin/   |

Адрес GraphQL — со слэшем в конце: так работает `app.mount`.

## Тесты

```bash
pytest
```

Тесты используют отдельную временную SQLite-БД.

## Структура проекта

```
lab2_vault/
├── alembic/            миграции (versions/ — сгенерированы через --autogenerate)
├── app/
│   ├── main.py         сборка приложения: роутер /auth, GraphQL, статика
│   ├── config.py       настройки (pydantic-settings, .env)
│   ├── cli.py          создание администратора
│   ├── db/             Base, движок, SessionLocal, get_db
│   ├── models/         User, OAuthClient, AuditEvent
│   ├── core/           passwords (Argon2id+pepper+zxcvbn), jwt (HS256), deps
│   ├── auth/           REST /auth/*: router, schemas, service
│   ├── audit/          write_event — единая точка записи аудита
│   ├── graphql/        schema.graphql, resolvers, context, directives, schema
│   └── static/         мини-админка (vanilla JS)
├── tests/
├── run.py
└── requirements.txt
```

## Примеры

REST:

```bash
curl -X POST localhost:8000/auth/login -H 'Content-Type: application/json' \
     -d '{"email":"you@example.org","password":"..."}'
# {"access_token":"eyJ...","token_type":"bearer"}
```

GraphQL (заголовок `Authorization: Bearer <token>`):

```graphql
{ me { email } }
```

```json
{ "data": { "me": { "email": "you@example.org" } } }
```

Без токена защищённые поля вернут ошибку `Authentication required`, для не-админа — `Admin only`.

## Аудит

События пишутся в `audit_events` в формате `<объект>.<действие>`: `user.created`,
`user.login.success`, `user.login.failure`, `client.created`, `user.disabled`.
Пароли, хэши и токены в аудит не попадают.
