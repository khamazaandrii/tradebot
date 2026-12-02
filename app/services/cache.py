"""In-memory TTL cache for per-ticker analyses, shared across all users.

A bare-ticker request ("BTC") produces the same analysis for everyone, so the
first answer is stored and served to later askers until it expires. Requests
with a custom question are personal and are never cached.
"""
import time


class AnalysisCache:
    def __init__(self, ttl_seconds: int) -> None:
        self._ttl = ttl_seconds
        self._items: dict[tuple[str, str], tuple[float, str]] = {}

    def get(self, ticker: str, lang: str) -> str | None:
        item = self._items.get((ticker, lang))
        if item is None:
            return None
        saved_at, answer = item
        if time.monotonic() - saved_at > self._ttl:
            del self._items[(ticker, lang)]
            return None
        return answer

    def set(self, ticker: str, lang: str, answer: str) -> None:
        now = time.monotonic()
        # Prune expired entries so the dict doesn't grow without bound.
        self._items = {
            key: value
            for key, value in self._items.items()
            if now - value[0] <= self._ttl
        }
        self._items[(ticker, lang)] = (now, answer)
