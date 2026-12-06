from sqlalchemy import select

from app.models import AuditEvent
from tests.conftest import STRONG_PASSWORD

CREDS = {"email": "alice@example.org", "password": STRONG_PASSWORD}


def test_register_login_me(client):
    r = client.post("/auth/register", json=CREDS)
    assert r.status_code == 201
    assert r.json()["token_type"] == "bearer"

    r = client.post("/auth/login", json=CREDS)
    assert r.status_code == 200
    token = r.json()["access_token"]

    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "alice@example.org"
    assert r.json()["is_admin"] is False


def test_weak_password_not_registered(client):
    r = client.post("/auth/register", json={**CREDS, "password": "password1234"})
    assert r.status_code == 400
    assert "weak" in r.json()["detail"].lower()


def test_duplicate_email_rejected(client):
    client.post("/auth/register", json=CREDS)
    assert client.post("/auth/register", json=CREDS).status_code == 409


def test_login_errors_are_indistinguishable(client):
    client.post("/auth/register", json=CREDS)
    wrong_pw = client.post("/auth/login", json={**CREDS, "password": "totally-wrong-pass-1"})
    no_user = client.post("/auth/login", json={"email": "ghost@example.org", "password": "whatever-123456"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json() == {"detail": "Invalid credentials"}


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_audit_events_written(client, db):
    client.post("/auth/register", json=CREDS)
    client.post("/auth/login", json={**CREDS, "password": "bad-password-12345"})
    client.post("/auth/login", json=CREDS)

    events = {e.event_type: e for e in db.scalars(select(AuditEvent))}
    assert {"user.created", "user.login.failure", "user.login.success"} <= events.keys()
    # пароль не должен попасть в аудит
    assert "password" not in str(events["user.login.failure"].metadata_json).lower()
