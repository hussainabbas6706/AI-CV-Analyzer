from uuid import uuid4

import jwt
import pytest

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


@pytest.fixture(autouse=True)
def auth_environment(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/test")
    monkeypatch.setenv("RABBITMQ_URL", "amqp://user:pass@localhost/")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET", "test-secret-with-at-least-32-characters")
    monkeypatch.setenv("JWT_EXPIRE_MINUTES", "60")


def test_password_hash_round_trip() -> None:
    password_hash = hash_password("strong-password")

    assert password_hash != "strong-password"
    assert verify_password("strong-password", password_hash)


def test_access_token_round_trip() -> None:
    public_id = uuid4()

    token = create_access_token(user_public_id=public_id)

    assert decode_access_token(token) == public_id


def test_invalid_access_token_is_rejected() -> None:
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not-a-valid-token")
