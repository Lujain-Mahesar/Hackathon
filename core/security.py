"""Password hashing and JWT helpers."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from core.config import get_jwt_secret

ALGORITHM = "HS256"
TOKEN_MINUTES = 60


class TokenError(Exception):
    """Base error for token problems."""


class MissingTokenError(TokenError):
    """Raised when no token was provided."""


class MalformedTokenError(TokenError):
    """Raised when the token cannot be read."""


class ExpiredTokenError(TokenError):
    """Raised when the token is past its expiry."""


class InvalidSignatureError(TokenError):
    """Raised when the token signature does not match."""


def hash_password(password):
    """Hash a plain password with bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, password_hash):
    """Return True when the password matches the stored hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_token(user_id):
    """Create a signed token for the given user id."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=TOKEN_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)


def decode_token(token):
    """Validate a token and return its claims."""
    if not token or not str(token).strip():
        raise MissingTokenError("No token was provided.")
    try:
        return jwt.decode(str(token), get_jwt_secret(), algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError as error:
        raise ExpiredTokenError("The token has expired.") from error
    except jwt.InvalidSignatureError as error:
        raise InvalidSignatureError("The token signature is invalid.") from error
    except jwt.InvalidTokenError as error:
        raise MalformedTokenError("The token is malformed.") from error
