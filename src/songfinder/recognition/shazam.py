"""Song recognition through Shazam, using the unofficial `shazamio` client."""

from __future__ import annotations

from typing import Any, Callable

from .base import RecognitionError
from .models import Track


def _metadata(track: dict[str, Any], title: str) -> str:
    for section in track.get("sections") or []:
        for item in section.get("metadata") or []:
            if item.get("title") == title:
                return str(item.get("text") or "")
    return ""


def _apple_music_link(track: dict[str, Any]) -> str:
    for option in (track.get("hub") or {}).get("options") or []:
        for action in option.get("actions") or []:
            if action.get("type") == "applemusicopen" and action.get("uri"):
                return action["uri"]
    return ""


def parse_shazam_response(data: dict[str, Any]) -> Track | None:
    """Turn Shazam's raw answer into a Track, or None when nothing matched."""
    track = data.get("track")
    if not data.get("matches") or not track:
        return None

    images = track.get("images") or {}
    links: dict[str, str] = {}
    shazam_url = track.get("url") or (track.get("share") or {}).get("href")
    if shazam_url:
        links["shazam"] = shazam_url
    apple = _apple_music_link(track)
    if apple:
        links["apple_music"] = apple

    return Track(
        title=track.get("title", ""),
        artist=track.get("subtitle", ""),
        album=_metadata(track, "Album"),
        year=_metadata(track, "Released"),
        genre=(track.get("genres") or {}).get("primary", ""),
        cover_url=images.get("coverarthq") or images.get("coverart") or "",
        key=str(track.get("key", "")),
        source="shazam",
        links=links,
    )


def _default_client():
    from shazamio import Shazam  # imported lazily: it loads a native extension

    return Shazam()


class ShazamRecognizer:
    name = "shazam"

    def __init__(self, client_factory: Callable[[], Any] = _default_client) -> None:
        self._client_factory = client_factory

    async def recognize(self, wav: bytes) -> Track | None:
        try:
            async with self._client_factory() as client:
                data = await client.recognize(wav)
        except Exception as exc:  # network, HTTP and decoding errors all mean "Shazam failed"
            raise RecognitionError(f"Shazam: {exc}") from exc
        return parse_shazam_response(data or {})
