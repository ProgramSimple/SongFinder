"""Similar-song suggestions from Deezer's free public API (no account or key needed)."""

from __future__ import annotations

from typing import Any, Awaitable, Callable
from urllib.parse import quote

from .base import RecognitionError
from .models import Track

API = "https://api.deezer.com"

GetJson = Callable[[str], Awaitable[dict[str, Any]]]


def parse_deezer_track(raw: dict[str, Any]) -> Track:
    album = raw.get("album") or {}
    links = {"deezer": f"https://www.deezer.com/track/{raw['id']}"} if raw.get("id") else {}
    return Track(
        title=raw.get("title", ""),
        artist=(raw.get("artist") or {}).get("name", ""),
        album=album.get("title", ""),
        cover_url=album.get("cover_medium") or album.get("cover_big") or "",
        key=str(raw.get("id", "")),
        source="deezer",
        links=links,
    )


async def _aiohttp_get(url: str) -> dict[str, Any]:
    import aiohttp

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json(content_type=None)


class DeezerSimilar:
    def __init__(self, get_json: GetJson = _aiohttp_get, max_same_artist: int = 3) -> None:
        self._get = get_json
        self._max_same_artist = max_same_artist

    async def similar(self, track: Track, limit: int = 10) -> list[Track]:
        try:
            return await self._similar(track, limit)
        except RecognitionError:
            raise
        except Exception as exc:
            raise RecognitionError(f"Deezer: {exc}") from exc

    async def _similar(self, seed: Track, limit: int) -> list[Track]:
        artist_id = await self._find_artist_id(seed)
        if artist_id is None:
            return []

        radio = await self._get(f"{API}/artist/{artist_id}/radio?limit={limit + 10}")
        result = self._pick(seed, (radio.get("data") or []), limit)
        if result:
            return result

        related = await self._get(f"{API}/artist/{artist_id}/related?limit=5")
        candidates: list[dict[str, Any]] = []
        for artist in related.get("data") or []:
            top = await self._get(f"{API}/artist/{artist['id']}/top?limit=2")
            candidates.extend(top.get("data") or [])
        return self._pick(seed, candidates, limit)

    async def _find_artist_id(self, seed: Track) -> int | None:
        queries = [f'artist:"{seed.artist}" track:"{seed.title}"', f'artist:"{seed.artist}"']
        for query in queries:
            found = await self._get(f"{API}/search?q={quote(query)}&limit=1")
            data = found.get("data") or []
            if data:
                return data[0]["artist"]["id"]
        return None

    def _pick(self, seed: Track, raw_tracks: list[dict[str, Any]], limit: int) -> list[Track]:
        picked: list[Track] = []
        seen = {seed.identity}
        same_artist = 0
        seed_artist = seed.artist.strip().casefold()
        for raw in raw_tracks:
            track = parse_deezer_track(raw)
            if track.identity in seen:
                continue
            if track.artist.strip().casefold() == seed_artist:
                if same_artist >= self._max_same_artist:
                    continue
                same_artist += 1
            seen.add(track.identity)
            picked.append(track)
            if len(picked) >= limit:
                break
        return picked
