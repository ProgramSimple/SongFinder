from urllib.parse import unquote

import pytest

from songfinder.recognition.base import RecognitionError
from songfinder.recognition.deezer import DeezerSimilar, parse_deezer_track
from songfinder.recognition.models import Track

SEED = Track(title="Blinding Lights", artist="The Weeknd")


class FakeDeezer:
    """Answers Deezer API URLs from fixtures; records every URL asked for."""

    def __init__(self, load_fixture, radio="deezer_radio.json", search="deezer_search.json"):
        self.load = load_fixture
        self.radio = radio
        self.search = search
        self.urls = []

    async def __call__(self, url):
        self.urls.append(unquote(url))
        if "/search" in url:
            return self.load(self.search) if self.search else {"data": []}
        if url.split("?")[0].endswith("/radio"):
            return self.load(self.radio) if self.radio else {"data": []}
        if url.split("?")[0].endswith("/related"):
            return self.load("deezer_related.json")
        if url.split("?")[0].endswith("/top"):
            return self.load("deezer_top.json")
        raise AssertionError(f"unexpected url {url}")


def test_parse_deezer_track(load_fixture):
    raw = load_fixture("deezer_radio.json")["data"][0]
    track = parse_deezer_track(raw)
    assert track.title == raw["title"]
    assert track.artist == raw["artist"]["name"]
    assert track.cover_url == raw["album"]["cover_medium"]
    assert track.source == "deezer"
    assert track.links["deezer"] == f"https://www.deezer.com/track/{raw['id']}"


async def test_similar_searches_seed_then_uses_artist_radio(load_fixture):
    fake = FakeDeezer(load_fixture)
    result = await DeezerSimilar(get_json=fake).similar(SEED, limit=10)
    assert 'artist:"The Weeknd" track:"Blinding Lights"' in fake.urls[0]
    assert "/artist/4050205/radio" in fake.urls[1]
    assert [t.title for t in result][:2] == ["Save Your Tears", 'Formula (From "Euphoria: Season 1" Soundtrack)']


async def test_similar_never_returns_the_seed_song(load_fixture):
    data = load_fixture("deezer_radio.json")
    seed_raw = dict(data["data"][0])
    seed = parse_deezer_track(seed_raw)
    fake = FakeDeezer(load_fixture)
    result = await DeezerSimilar(get_json=fake).similar(seed, limit=10)
    assert seed.identity not in {t.identity for t in result}


async def test_similar_caps_songs_by_the_seed_artist(load_fixture):
    fake = FakeDeezer(load_fixture)
    result = await DeezerSimilar(get_json=fake, max_same_artist=1).similar(SEED, limit=10)
    assert sum(1 for t in result if t.artist == "The Weeknd") == 1


async def test_similar_respects_limit(load_fixture):
    result = await DeezerSimilar(get_json=FakeDeezer(load_fixture)).similar(SEED, limit=2)
    assert len(result) == 2


async def test_similar_falls_back_to_related_artists_top_tracks(load_fixture):
    fake = FakeDeezer(load_fixture, radio=None)
    result = await DeezerSimilar(get_json=fake).similar(SEED, limit=10)
    assert any("/related" in u for u in fake.urls)
    assert "Don't Stop The Music" in [t.title for t in result]


async def test_similar_returns_empty_when_song_not_on_deezer(load_fixture):
    fake = FakeDeezer(load_fixture, search=None)
    assert await DeezerSimilar(get_json=fake).similar(SEED) == []


async def test_similar_wraps_network_errors():
    async def failing(url):
        raise OSError("dns failure")

    with pytest.raises(RecognitionError, match="dns failure"):
        await DeezerSimilar(get_json=failing).similar(SEED)
