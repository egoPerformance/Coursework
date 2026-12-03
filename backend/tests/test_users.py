from app.crud import user as crud_user
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


async def _register_and_login(
    client: AsyncClient,
    username: str = "alice",
    email: str = "alice@example.com",
    password: str = "Password123!",
) -> str:
    reg = await client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )
    assert reg.status_code == 201
    login = await client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_read_users_me_success(client: AsyncClient):
    token = await _register_and_login(client)
    response = await client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"


async def test_read_users_me_unauthorized(client: AsyncClient):
    no_token = await client.get("/users/me")
    assert no_token.status_code == 401

    bad_token = await client.get(
        "/users/me", headers={"Authorization": "Bearer invalid.token.here"}
    )
    assert bad_token.status_code == 401


async def test_read_users_me_inactive_user(
    client: AsyncClient, db_session: AsyncSession
):
    token = await _register_and_login(client)
    user = await crud_user.get_user_by_email(db_session, "alice@example.com")
    assert user is not None
    user.is_active = False
    await db_session.commit()

    response = await client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403


async def test_update_user_me_success(client: AsyncClient):
    token = await _register_and_login(client)
    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"username": "alice_updated", "email": "Alice.New@example.com"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "alice_updated"
    assert data["email"] == "alice.new@example.com"


async def test_update_user_me_duplicate_email_returns_400(client: AsyncClient):
    token_alice = await _register_and_login(
        client, username="alice", email="alice@example.com"
    )
    await _register_and_login(client, username="bob", email="bob@example.com")

    response = await client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token_alice}"},
        json={"email": "BOB@example.com"},
    )
    assert response.status_code == 400


async def test_change_password_success(client: AsyncClient):
    token = await _register_and_login(client, password="OldPassword123!")

    change_resp = await client.post(
        "/users/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "OldPassword123!", "new_password": "NewPassword456!"},
    )
    assert change_resp.status_code == 204

    old_login = await client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200


async def test_change_password_wrong_old_password(client: AsyncClient):
    token = await _register_and_login(client, password="OldPassword123!")
    response = await client.post(
        "/users/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"old_password": "WrongOldPassword!", "new_password": "NewPassword456!"},
    )
    assert response.status_code == 400
