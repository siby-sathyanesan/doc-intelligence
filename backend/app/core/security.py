from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

_password_hash = PasswordHash.recommended()
_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return _password_hash.verify(password, hashed)


def create_access_token(user_uuid: str) -> str:
    expires = datetime.now(UTC) + timedelta(seconds=settings.JWT_TTL_SECONDS)
    token = jwt.encode(
        {"sub": user_uuid, "exp": expires},
        settings.JWT_SECRET,
        algorithm=_ALGORITHM,
    )
    return token if isinstance(token, str) else token.decode()


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid token") from exc
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise UnauthorizedError("Invalid token")
    return subject
