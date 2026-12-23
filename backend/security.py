"""Password hashing, JWT token management, and RBAC dependencies."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

import bcrypt
import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.database import Database

from backend.config import get_settings
from backend.database import get_db

logger = logging.getLogger(__name__)

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt with per-password random salt."""
    pw_bytes = plain_password.encode("utf-8")
    if len(pw_bytes) > 72:
        raise ValueError("Password exceeds 72-byte bcrypt maximum length.")
    return bcrypt.hashpw(pw_bytes, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify plaintext password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(
    subject: str,
    role: str,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    ttl = expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    exp = now + ttl
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(
        payload,
        settings.resolved_jwt_secret(),
        algorithm=settings.jwt_algorithm,
    )
    return token, int(ttl.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.resolved_jwt_secret(),
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Authenticate Bearer JWT and return the active user document."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id or not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
        )

    user = db["users"].find_one({"_id": ObjectId(user_id)})
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[..., dict[str, Any]]:
    """FastAPI dependency factory enforcing role-based access control."""

    def _role_guard(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role(s): {', '.join(allowed_roles)}.",
            )
        return current_user

    return _role_guard


_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_REDIS_CLIENT: Any = None
_REDIS_URL_BOUND: str = ""

_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, 0, now - window_ms)
local count = redis.call('ZCARD', key)
if count >= limit then
  return 0
end
redis.call('ZADD', key, now, member)
redis.call('PEXPIRE', key, window_ms)
return 1
"""


def set_redis_client_for_tests(client: Any | None) -> None:
    """Inject a mock/fakeredis client in tests or reset to env-driven client."""
    global _REDIS_CLIENT, _REDIS_URL_BOUND
    _REDIS_CLIENT = client
    _REDIS_URL_BOUND = "__test__" if client is not None else ""


def _get_redis_client() -> Any | None:
    global _REDIS_CLIENT, _REDIS_URL_BOUND
    settings = get_settings()
    if _REDIS_URL_BOUND == "__test__" and _REDIS_CLIENT is not None:
        return _REDIS_CLIENT
    url = settings.redis_url.strip()
    if not url:
        return None
    if _REDIS_CLIENT is None or _REDIS_URL_BOUND != url:
        try:
            import redis  # type: ignore

            _REDIS_CLIENT = redis.Redis.from_url(
                url,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
                decode_responses=True,
            )
            _REDIS_URL_BOUND = url
        except Exception as exc:
            logger.warning("Failed to initialize Redis client (%s); using local fallback.", exc)
            _REDIS_CLIENT = None
            _REDIS_URL_BOUND = ""
    return _REDIS_CLIENT


def _check_memory_limit(key: str, max_requests: int, window_seconds: int) -> bool:
    now = time.monotonic()
    cutoff = now - window_seconds
    with _RATE_LOCK:
        q = _RATE_BUCKETS[key]
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= max_requests:
            return False
        q.append(now)
        return True


def reset_memory_rate_limits() -> None:
    with _RATE_LOCK:
        _RATE_BUCKETS.clear()


def _check_redis_sliding_window(
    redis_client: Any,
    key: str,
    now_ms: int,
    window_ms: int,
    limit: int,
    member: str,
) -> bool:
    """Execute atomic Lua sliding window on Redis, falling back to ZSET pipeline on Lua-less mocks."""
    try:
        allowed = redis_client.eval(
            _SLIDING_WINDOW_LUA,
            1,
            key,
            now_ms,
            window_ms,
            limit,
            member,
        )
        return int(allowed) != 0
    except Exception as exc:
        if "unknown command 'eval'" not in str(exc).lower():
            raise
        cutoff = now_ms - window_ms
        redis_client.zremrangebyscore(key, 0, cutoff)
        if int(redis_client.zcard(key)) >= limit:
            return False
        redis_client.zadd(key, {member: now_ms})
        redis_client.pexpire(key, window_ms)
        return True


def rate_limit(bucket: str, max_requests: int = 60, window_seconds: int = 60) -> Callable[..., None]:
    """Distributed Redis sliding-window rate limiter with safe per-process fallback."""

    def _limiter(request: Request) -> None:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return
        # Skip in test mode unless tests explicitly inject a Redis client to exercise rate limiting
        if settings.environment.lower() == "test" and _REDIS_URL_BOUND != "__test__":
            return

        client_host = request.client.host if request.client else "unknown"
        key = f"civiclens:rl:{bucket}:{client_host}"
        redis_client = _get_redis_client()

        if redis_client is not None:
            try:
                now_ms = int(time.time() * 1000)
                member = f"{now_ms}-{uuid.uuid4().hex[:8]}"
                allowed = _check_redis_sliding_window(
                    redis_client,
                    key,
                    now_ms,
                    window_seconds * 1000,
                    max_requests,
                    member,
                )
                if not allowed:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Rate limit exceeded. Please wait a moment and try again.",
                    )
                return
            except HTTPException:
                raise
            except Exception as exc:
                logger.warning("Redis rate limiter unavailable (%s); fail_open=%s.", exc, settings.rate_limit_fail_open)
                if not settings.rate_limit_fail_open:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Rate limit service temporarily unavailable.",
                    ) from exc

        if not _check_memory_limit(key, max_requests, window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
            )

    return _limiter
