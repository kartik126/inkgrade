# Unit tests for auth service — mocks the DB, no live connection required.
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.auth import (
    authenticate_user,
    create_access_token,
    create_user,
    decode_access_token,
    hash_password,
    verify_password,
)


# ─── Password hashing ────────────────────────────────────────────────────────

def test_hash_and_verify_password():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed)


def test_verify_wrong_password():
    hashed = hash_password("correct")
    assert not verify_password("wrong", hashed)


# ─── JWT ─────────────────────────────────────────────────────────────────────

def test_create_and_decode_token():
    user_id = uuid.uuid4()
    token = create_access_token(user_id)
    decoded = decode_access_token(token)
    assert decoded == str(user_id)


def test_decode_invalid_token():
    assert decode_access_token("not.a.token") is None


# ─── create_user ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_user_success():
    db = AsyncMock()
    db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=None))
    db.flush = AsyncMock()
    db.refresh = AsyncMock()

    user = await create_user(db, "teacher@school.com", "password123", "Jane Smith")
    assert user.email == "teacher@school.com"
    assert user.full_name == "Jane Smith"
    assert user.hashed_password != "password123"


@pytest.mark.asyncio
async def test_create_user_duplicate_email():
    existing = MagicMock()
    db = AsyncMock()
    db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=existing))

    with pytest.raises(ValueError, match="already registered"):
        await create_user(db, "dup@school.com", "password123", "Jane")


# ─── authenticate_user ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_authenticate_valid_credentials():
    user = MagicMock()
    user.hashed_password = hash_password("correct_pass")

    db = AsyncMock()
    db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=user))

    result = await authenticate_user(db, "teacher@school.com", "correct_pass")
    assert result is user


@pytest.mark.asyncio
async def test_authenticate_wrong_password():
    user = MagicMock()
    user.hashed_password = hash_password("correct_pass")

    db = AsyncMock()
    db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=user))

    result = await authenticate_user(db, "teacher@school.com", "wrong_pass")
    assert result is None


@pytest.mark.asyncio
async def test_authenticate_nonexistent_user():
    db = AsyncMock()
    db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=None))

    result = await authenticate_user(db, "nobody@school.com", "pass")
    assert result is None
