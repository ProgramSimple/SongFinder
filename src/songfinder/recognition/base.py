"""Interfaces shared by the recognizers and similar-song providers."""

from __future__ import annotations

from typing import Protocol

from .models import Track


class RecognitionError(Exception):
    """A recognition service could not be reached or returned an error."""


class Recognizer(Protocol):
    name: str

    async def recognize(self, wav: bytes) -> Track | None:
        """Return the matched song, None when there is no match; raise RecognitionError on failure."""
        ...


class SimilarProvider(Protocol):
    async def similar(self, track: Track, limit: int = 10) -> list[Track]:
        ...
