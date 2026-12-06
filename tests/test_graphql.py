from tests.conftest import STRONG_PASSWORD

URL = "/graphql/"


def gql(client, query, variables=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return client.post(URL, json={"query": query, "variables": variables or {}}, headers=headers).json()


def test_protected_fields_without_token(client):
    assert gql(client, "{ me { email } }")["errors"][0]["message"] == "Authentication required"
    assert gql(client, "{ users { email } }")["errors"][0]["message"] == "Authentication required"


def test_users_requires_admin(client, user_token):
    res = gql(client, "{ users { email } }", token=user_token)
    assert res["errors"][0]["message"] == "Admin only"


def test_me_with_token(client, user_token):
    res = gql(client, "{ me { email isAdmin } }", token=user_token)
    assert res["data"]["me"] == {"email": "user@example.org", "isAdmin": False}


def test_admin_lists_users_with_search(client, admin_token, user_token):
    res = gql(client, '{ users(search: "user@") { email } }', token=admin_token)
    assert res["data"]["users"] == [{"email": "user@example.org"}]


def test_register_user_mutation(client):
    res = gql(
        client,
        "mutation($e: String!, $p: String!) { registerUser(email: $e, password: $p) { accessToken tokenType } }",
        {"e": "bob@example.org", "p": STRONG_PASSWORD},
    )
    assert res["data"]["registerUser"]["tokenType"] == "bearer"


def test_register_user_weak_password(client):
    res = gql(
        client,
        'mutation { registerUser(email: "bob@example.org", password: "password1234") { accessToken } }',
    )
    assert "weak" in res["errors"][0]["message"].lower()


def test_create_client_and_audit(client, admin_token):
    res = gql(client, 'mutation { createClient(name: "My App") { clientId name isConfidential redirectUris } }',
              token=admin_token)
    created = res["data"]["createClient"]
    assert created["name"] == "My App" and created["isConfidential"] is True

    listed = gql(client, "{ clients { name } }", token=admin_token)["data"]["clients"]
    assert listed == [{"name": "My App"}]

    events = gql(client, '{ auditEvents(eventType: "client.created") { eventType metadata createdAt } }',
                 token=admin_token)["data"]["auditEvents"]
    assert len(events) == 1 and events[0]["metadata"] == {"name": "My App"}


def test_disable_user_blocks_token(client, admin_token, user_token):
    uid = gql(client, '{ users(search: "user@") { id } }', token=admin_token)["data"]["users"][0]["id"]
    res = gql(client, "mutation($id: ID!) { disableUser(userId: $id) { isActive } }", {"id": uid}, admin_token)
    assert res["data"]["disableUser"]["isActive"] is False
    # токен отключённого пользователя больше не работает
    assert gql(client, "{ me { email } }", token=user_token)["errors"][0]["message"] == "Authentication required"


def test_disable_unknown_user(client, admin_token):
    res = gql(client, 'mutation { disableUser(userId: "999") { id } }', token=admin_token)
    assert res["errors"][0]["message"] == "User not found"
