import json
import time
from typing import Any

from app.core.config import settings


class CacheBackend:
    """Modular cache using Redis when configured/reachable, falling back cleanly to in-memory TTL cache."""

    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, str]] = {}
        self._redis = None
        if settings.redis_url:
            try:
                import redis
                client = redis.from_url(settings.redis_url, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    def get_json(self, key: str) -> Any | None:
        if self._redis is not None:
            raw = self._redis.get(key)
            return json.loads(raw) if raw else None
        entry = self._memory.get(key)
        if not entry:
            return None
        expires_at, raw = entry
        if expires_at and time.time() > expires_at:
            self._memory.pop(key, None)
            return None
        return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        raw = json.dumps(value, default=str)
        if self._redis is not None:
            self._redis.setex(key, ttl_seconds, raw)
            return
        expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else 0.0
        self._memory[key] = (expires_at, raw)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            self._redis.delete(key)
        self._memory.pop(key, None)


cache = CacheBackend()
