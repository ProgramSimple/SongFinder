"""Song recognition through the official AudD API (https://audd.io), used as a fallback."""

from __future__ import annotations

from typing import Any, Awaitable, Callable

from .base import RecognitionError
from .models import Track

AUDD_URL = "https://api.audd.io/"

PostFn = Callable[[str, dict[str, str], bytes], Awaitable[dict[str, Any]]]


def parse_audd_response(data: dict[str, Any]) -> Track | None:
    if data.get("status") == "error":
        error = data.get("error") or {}
        raise RecognitionError(f"AudD: {error.get('error_message', 'unknown error')}")
    result = data.get("result")
    if not result:
        return None

    apple = result.get("apple_music") or {}
    spotify = result.get("spotify") or {}

    cover = ""
    artwork_url = (apple.get("artwork") or {}).get("url", "")
    if artwork_url:
        cover = artwork_url.replace("{w}", "600").replace("{h}", "600")
    else:
        images = (spotify.get("album") or {}).get("images") or []
        if images:
            cover = images[0].get("url", "")

    genres = [g for g in apple.get("genreNames") or [] if g != "Music"]

    links: dict[str, str] = {}
    spotify_url = (spotify.get("external_urls") or {}).get("spotify")
    if spotify_url:
        links["spotify"] = spotify_url
    if apple.get("url"):
        links["apple_music"] = apple["url"]

    return Track(
        title=result.get("title", ""),
        artist=result.get("artist", ""),
        album=result.get("album", "") or "",
        year=(result.get("release_date") or "")[:4],
        genre=genres[0] if genres else "",
        cover_url=cover,
        key=spotify.get("id") or result.get("song_link", ""),
        source="audd",
        links=links,
    )


async def _aiohttp_post(url: str, fields: dict[str, str], audio: bytes) -> dict[str, Any]:
    import aiohttp

    form = aiohttp.FormData()
    for name, value in fields.items():
        form.add_field(name, value)
    form.add_field("file", audio, filename="clip.wav", content_type="audio/wav")
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, data=form) as response:
            response.raise_for_status()
            return await response.json(content_type=None)


class AuddRecognizer:
    name = "audd"

    def __init__(self, api_token: str, post: PostFn = _aiohttp_post) -> None:
        self._token = api_token
        self._post = post

    async def recognize(self, wav: bytes) -> Track | None:
        fields = {"api_token": self._token, "return": "apple_music,spotify"}
        try:
            data = await self._post(AUDD_URL, fields, wav)
        except Exception as exc:
            raise RecognitionError(f"AudD: {exc}") from exc
        return parse_audd_response(data)
