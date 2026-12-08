"""Tests for password hashing and JWT handling."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from core.config import get_jwt_secret
from core.security import (
    ExpiredTokenError,
    InvalidSignatureError,
    MalformedTokenError,
    MissingTokenError,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)

ALGORITHM = "HS256"


def test_hash_and_verify_password():
    password_hash = hash_password("correct horse battery")
    assert password_hash != "correct horse battery"
    assert verify_password("correct horse battery", password_hash)
    assert not verify_password("wrong password", password_hash)


def test_token_has_expected_claims():
    claims = decode_token(create_token(42))
    assert claims["sub"] == "42"
    assert claims["exp"] - claims["iat"] == 3600


def test_decode_returns_claims_for_valid_token():
    token = create_token(7)
    assert decode_token(token)["sub"] == "7"


def test_expired_token_raises_clear_error():
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "1",
        "iat": int((now - timedelta(minutes=120)).timestamp()),
        "exp": int((now - timedelta(minutes=60)).timestamp()),
    }
    token = jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)
    with pytest.raises(ExpiredTokenError):
        decode_token(token)


def test_invalid_signature_raises_clear_error():
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "1",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=60)).timestamp()),
    }
    token = jwt.encode(payload, "some-other-secret", algorithm=ALGORITHM)
    with pytest.raises(InvalidSignatureError):
        decode_token(token)


def test_malformed_token_raises_clear_error():
    with pytest.raises(MalformedTokenError):
        decode_token("this-is-not-a-token")


def test_missing_token_raises_clear_error():
    with pytest.raises(MissingTokenError):
        decode_token(None)
    with pytest.raises(MissingTokenError):
        decode_token("")
    with pytest.raises(MissingTokenError):
        decode_token("   ")
