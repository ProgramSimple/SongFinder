import pytest

from songfinder.recognition.audd import AUDD_URL, AuddRecognizer, parse_audd_response
from songfinder.recognition.base import RecognitionError


def test_parse_match(load_fixture):
    track = parse_audd_response(load_fixture("audd_match.json"))
    assert track.title == "Warriors"
    assert track.artist == "Imagine Dragons"
    assert track.album == "Warriors"
    assert track.year == "2014"
    assert track.genre == "Alternative"
    assert track.source == "audd"
    assert track.cover_url == "https://is5-ssl.mzstatic.com/image/thumb/Music128/v4/a.jpg/600x600bb.jpg"
    assert track.links["spotify"] == "https://open.spotify.com/track/1lgN0A2Vki2FTON5PYq42m"
    assert track.links["apple_music"] == "https://music.apple.com/us/album/warriors/1440831203?i=1440831624"


def test_parse_uses_spotify_cover_when_apple_music_missing(load_fixture):
    data = load_fixture("audd_match.json")
    del data["result"]["apple_music"]
    track = parse_audd_response(data)
    assert track.cover_url == "https://i.scdn.co/image/abc"
    assert track.genre == ""


def test_parse_no_match_returns_none(load_fixture):
    assert parse_audd_response(load_fixture("audd_nomatch.json")) is None


def test_parse_error_raises_with_service_message(load_fixture):
    with pytest.raises(RecognitionError, match="authorization failed"):
        parse_audd_response(load_fixture("audd_error.json"))


async def test_recognizer_posts_token_and_audio(load_fixture):
    calls = []

    async def fake_post(url, fields, audio):
        calls.append((url, fields, audio))
        return load_fixture("audd_match.json")

    recognizer = AuddRecognizer("secret-token", post=fake_post)
    track = await recognizer.recognize(b"RIFFwav")
    assert track.title == "Warriors"
    url, fields, audio = calls[0]
    assert url == AUDD_URL
    assert fields["api_token"] == "secret-token"
    assert fields["return"] == "apple_music,spotify"
    assert audio == b"RIFFwav"


async def test_recognizer_wraps_network_errors():
    async def failing_post(url, fields, audio):
        raise OSError("connection refused")

    with pytest.raises(RecognitionError, match="connection refused"):
        await AuddRecognizer("t", post=failing_post).recognize(b"RIFF")
