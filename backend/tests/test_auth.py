from app.crud import user as crud_user
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


async def test_register_success(client: AsyncClient):
    response = await client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "Alice@Example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"
    assert data["is_active"] is True
    assert "hashed_password" not in data
    assert "password" not in data


async def test_register_duplicate_email_case_insensitive(client: AsyncClient):
    payload = {
        "username": "alice",
        "email": "alice@example.com",
        "password": "Password123!",
    }
    first = await client.post("/auth/register", json=payload)
    assert first.status_code == 201

    duplicate = await client.post(
        "/auth/register",
        json={
            "username": "alice2",
            "email": "ALICE@EXAMPLE.COM",
            "password": "Password123!",
        },
    )
    assert duplicate.status_code == 400


async def test_register_validation_errors(client: AsyncClient):
    short_pw = await client.post(
        "/auth/register",
        json={"username": "bob", "email": "bob@example.com", "password": "123"},
    )
    assert short_pw.status_code == 422

    too_long_cyrillic_pw = await client.post(
        "/auth/register",
        json={
            "username": "bob",
            "email": "bob@example.com",
            "password": "п" * 40,
        },
    )
    assert too_long_cyrillic_pw.status_code == 422


async def test_login_success_and_case_insensitive_email(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )

    response = await client.post(
        "/auth/login",
        data={"username": "ALICE@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )

    response = await client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "WrongPassword!"},
    )
    assert response.status_code == 401


async def test_login_inactive_user_forbidden(
    client: AsyncClient, db_session: AsyncSession
):
    await client.post(
        "/auth/register",
        json={
            "username": "blocked",
            "email": "blocked@example.com",
            "password": "Password123!",
        },
    )
    user = await crud_user.get_user_by_email(db_session, "blocked@example.com")
    assert user is not None
    user.is_active = False
    await db_session.commit()

    response = await client.post(
        "/auth/login",
        data={"username": "blocked@example.com", "password": "Password123!"},
    )
    assert response.status_code == 403
