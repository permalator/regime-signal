"""Security and authentication middleware."""

import secrets
import uuid
from datetime import datetime, timedelta
from typing import Callable

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from regime_signal.core.config import get_settings
from regime_signal.core.logging import get_logger, log_context

settings = get_settings()
logger = get_logger(__name__)

security = HTTPBearer(auto_error=False)


class JWTTokenData(BaseModel):
    """JWT token data."""

    sub: str | int = None
    exp: datetime | None = None


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)

    to_encode.update({"exp": expire.timestamp()})
    encoded = jwt.encode(to_encode, settings.secret_key, algorithm="HS256")
    return encoded


def decode_access_token(token: str) -> JWTTokenData:
    """Decode JWT access token."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return JWTTokenData(
            sub=payload.get("sub"),
            exp=datetime.fromtimestamp(payload.get("exp", 0)),
        )
    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = None,
) -> int | None:
    """Get current user ID from JWT token."""
    if credentials is None:
        return None

    token_data = decode_access_token(credentials.credentials)
    return token_data.sub


class SecurityMiddleware:
    """Security middleware for FastAPI."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        from fastapi import Request

        request = Request(scope, receive)
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))

                security_headers = [
                    (b"X-Content-Type-Options", b"nosniff"),
                    (b"X-Frame-Options", b"DENY"),
                    (b"X-XSS-Protection", b"1; mode=block"),
                    (b"Strict-Transport-Security", b"max-age=31536000"),
                    (b"X-Request-ID", request_id.encode()),
                ]

                headers.extend(security_headers)
                message["headers"] = headers

            await send(message)

        with log_context(request_id=request_id):
            logger.info("Incoming request")

        await self.app(scope, receive, send_with_headers)


def generate_secret_key() -> str:
    """Generate a secure random secret key."""
    return secrets.token_hex(32)
