"""Server-side sessions and login rate limiting, stored in Redis."""

import hashlib
import os
import secrets
import time

import redis

IDLE_SECONDS = 30 * 60
ABSOLUTE_SECONDS = 4 * 60 * 60
MAX_LOGIN_ATTEMPTS = 5
LOCK_SECONDS = 15 * 60
COOKIE_NAME = "session"

client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True
)


def _key(prefix: str, value: str) -> str:
    return f"{prefix}:{hashlib.sha256(value.encode()).hexdigest()}"


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    key = _key("session", token)
    with client.pipeline() as pipe:
        pipe.hset(key, mapping={"user_id": user_id, "created": int(time.time())})
        pipe.expire(key, IDLE_SECONDS)
        # Remember the user's sessions so they can all be ended at once.
        pipe.sadd(f"user_sessions:{user_id}", key)
        pipe.expire(f"user_sessions:{user_id}", ABSOLUTE_SECONDS)
        pipe.execute()
    return token


def delete_user_sessions(user_id: int) -> None:
    index = f"user_sessions:{user_id}"
    client.delete(index, *client.smembers(index))


def read_session(token: str | None) -> int | None:
    """Return the user id and extend the idle timer, or None if expired."""
    if not token:
        return None
    key = _key("session", token)
    data = client.hgetall(key)
    if not data:
        return None
    remaining = int(data["created"]) + ABSOLUTE_SECONDS - int(time.time())
    if remaining <= 0:
        client.delete(key)
        return None
    client.expire(key, min(IDLE_SECONDS, remaining))
    return int(data["user_id"])


def delete_session(token: str | None) -> None:
    if token:
        client.delete(_key("session", token))


def login_allowed(email: str) -> bool:
    """Count an attempt and say whether it may go ahead."""
    key = _key("login", email)
    attempts = client.incr(key)
    if attempts == 1:
        client.expire(key, LOCK_SECONDS)
    return attempts <= MAX_LOGIN_ATTEMPTS


def clear_login_attempts(email: str) -> None:
    client.delete(_key("login", email))
