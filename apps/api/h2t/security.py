import hashlib
import os
import secrets
import time
from collections import defaultdict, deque
from argon2 import PasswordHasher
from cryptography.fernet import Fernet
from fastapi import HTTPException

hasher = PasswordHasher()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def token():
    return secrets.token_urlsafe(32)


def encrypt(value):
    key = os.environ.get("CREDENTIAL_KEY")
    if not key:
        raise HTTPException(503, "CREDENTIAL_KEY chưa được cấu hình")
    return Fernet(key.encode()).encrypt(value.encode()).decode()


# Redis coordinates limits across API workers. In-memory limits are for isolated local tests.
attempts = defaultdict(deque)


def limit(key, maximum=20, window=60):
    url = os.getenv("REDIS_URL")
    if url:
        import redis

        try:
            client = redis.Redis.from_url(
                url, socket_connect_timeout=2, socket_timeout=2
            )
            count = client.eval(
                "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]); end; return n",
                1,
                "h2t:limit:" + digest(key),
                window,
            )
            if count > maximum:
                raise HTTPException(429, "Quá nhiều yêu cầu")
            return
        except redis.RedisError:
            raise HTTPException(503, "Dịch vụ giới hạn yêu cầu tạm thời không khả dụng")
    if len(attempts) > 10000:
        attempts.clear()
    now = time.monotonic()
    queue = attempts[key]
    while queue and queue[0] < now - window:
        queue.popleft()
    if len(queue) >= maximum:
        raise HTTPException(429, "Quá nhiều yêu cầu")
    queue.append(now)
