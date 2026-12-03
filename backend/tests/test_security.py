from datetime import datetime, timedelta, timezone

import pytest
from app.core.config import settings
from app.core.security import create_token, decode_token, hash_password, verify_password
from jose import JWTError, jwt


def test_password_hashing_and_verification():
    raw_password = "StrongPassword123!"
    hashed = hash_password(raw_password)

    assert hashed != raw_password
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False


def test_create_and_decode_token():
    token = create_token(user_id=42, email="user@example.com")
    payload = decode_token(token)

    assert payload["sub"] == "42"
    assert payload["email"] == "user@example.com"
    assert "exp" in payload


def test_decode_invalid_token_raises():
    with pytest.raises(JWTError):
        decode_token("invalid.jwt.token")


def test_decode_expired_token_raises():
    expired_payload = {
        "sub": "1",
        "email": "user@example.com",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
    }
    expired_token = jwt.encode(
        expired_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    with pytest.raises(JWTError):
        decode_token(expired_token)
