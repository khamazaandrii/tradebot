"""In-memory user state. To be replaced by a real database at stage 4:
state is lost on restart and daily counters reset with the process."""
import datetime as dt
from collections import defaultdict

DEFAULT_LANG = "uk"


class MemoryStorage:
    def __init__(self) -> None:
        self._lang: dict[int, str] = {}
        self._usage: defaultdict[tuple[int, dt.date], int] = defaultdict(int)

    def get_lang(self, user_id: int) -> str:
        return self._lang.get(user_id, DEFAULT_LANG)

    def set_lang(self, user_id: int, lang: str) -> None:
        self._lang[user_id] = lang

    def requests_today(self, user_id: int) -> int:
        return self._usage[(user_id, dt.date.today())]

    def register_request(self, user_id: int) -> None:
        self._usage[(user_id, dt.date.today())] += 1
