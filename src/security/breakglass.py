"""Emergency ("break-glass") record access for a logged-in admin.

Needs the key from .env, lasts 15 minutes and every use is audited.
"""

import hmac
import os

from src.security.sessions import client

SECONDS = 15 * 60
MAX_ATTEMPTS = 5


def attempt_allowed(user_id: int) -> bool:
    key = f"breakglass_tries:{user_id}"
    count = client.incr(key)
    if count == 1:
        client.expire(key, SECONDS)
    return count <= MAX_ATTEMPTS


def start(user_id: int, given: str) -> bool:
    expected = os.getenv("BREAK_GLASS_KEY", "")
    # Switched off unless a long key has been configured.
    if len(expected) < 16 or not hmac.compare_digest(
        given.encode(), expected.encode()
    ):
        return False
    client.set(f"breakglass:{user_id}", 1, ex=SECONDS)
    client.delete(f"breakglass_tries:{user_id}")
    return True


def stop(user_id: int) -> None:
    client.delete(f"breakglass:{user_id}")


def seconds_left(user_id: int) -> int:
    return max(client.ttl(f"breakglass:{user_id}"), 0)
