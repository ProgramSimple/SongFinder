"""The list of songs found so far, saved as a small JSON file in the user's data folder."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .recognition.models import Track

log = logging.getLogger(__name__)

REPEAT_WINDOW = timedelta(minutes=10)  # the same song found again within this window is one entry


@dataclass
class HistoryEntry:
    track: Track
    found_at: datetime


class HistoryStore:
    def __init__(self, path: Path, max_entries: int = 500) -> None:
        self._path = Path(path)
        self._max = max_entries
        self._entries = self._load()

    def entries(self) -> list[HistoryEntry]:
        return list(self._entries)

    def add(self, track: Track, when: datetime | None = None) -> HistoryEntry:
        when = when or datetime.now().replace(microsecond=0)
        if self._entries:
            latest = self._entries[0]
            if latest.track.identity == track.identity and when - latest.found_at <= REPEAT_WINDOW:
                self._entries[0] = HistoryEntry(track, when)
                self._save()
                return self._entries[0]
        entry = HistoryEntry(track, when)
        self._entries = [entry, *self._entries][: self._max]
        self._save()
        return entry

    def remove(self, index: int) -> None:
        del self._entries[index]
        self._save()

    def clear(self) -> None:
        self._entries = []
        self._save()

    def _load(self) -> list[HistoryEntry]:
        if not self._path.exists():
            return []
        text = self._path.read_text(encoding="utf-8")
        try:
            return [
                HistoryEntry(Track.from_dict(item["track"]), datetime.fromisoformat(item["found_at"]))
                for item in json.loads(text)
            ]
        except (ValueError, KeyError, TypeError) as exc:
            log.warning("history file unreadable (%s); starting fresh, old copy kept as .bak", exc)
            self._path.with_name(self._path.name + ".bak").write_text(text, encoding="utf-8")
            return []

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        data = [{"track": e.track.to_dict(), "found_at": e.found_at.isoformat()} for e in self._entries]
        tmp = self._path.with_name(self._path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self._path)
