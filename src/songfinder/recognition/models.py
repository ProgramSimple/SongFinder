"""The song description shared by every recognizer, similar-song provider and the UI."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from urllib.parse import quote


def search_links(title: str, artist: str) -> dict[str, str]:
    """Search links that work for any song, even when a provider gives no direct link."""
    query = quote(f"{title} {artist}".strip())
    return {
        "youtube": f"https://www.youtube.com/results?search_query={query}",
        "spotify": f"https://open.spotify.com/search/{query}",
    }


@dataclass
class Track:
    title: str
    artist: str
    album: str = ""
    year: str = ""
    genre: str = ""
    cover_url: str = ""
    key: str = ""  # the provider's own id for this song
    source: str = ""  # "shazam", "audd" or "deezer"
    links: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.links = {**search_links(self.title, self.artist), **self.links}

    @property
    def identity(self) -> tuple[str, str]:
        """Provider-independent identity, used to spot the same song found twice."""
        return (self.title.strip().casefold(), self.artist.strip().casefold())

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Track:
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})
