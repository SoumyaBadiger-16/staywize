from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings
from app.modules.auth.models import Role, User

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_token(
    user: User, token_type: str, expires_delta: timedelta
) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    jti = str(uuid4())
    expires_at = now + expires_delta
    payload = {
        "sub": str(user.id),
        "org": str(user.organization_id) if user.organization_id else None,
        "role": user.role.value if isinstance(user.role, Role) else user.role,
        "type": token_type,
        "jti": jti,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGORITHM)
    return token, jti, expires_at


def decode_token(token: str, expected_type: str) -> dict[str, object]:
    payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGORITHM])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("Unexpected token type")
    return payload
