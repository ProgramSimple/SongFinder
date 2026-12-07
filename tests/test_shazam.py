import pytest

from songfinder.recognition.base import RecognitionError
from songfinder.recognition.shazam import ShazamRecognizer, parse_shazam_response


def test_parse_full_match(load_fixture):
    track = parse_shazam_response(load_fixture("shazam_match.json"))
    assert track is not None
    assert track.title == "Blinding Lights"
    assert track.artist == "The Weeknd"
    assert track.album == "After Hours"
    assert track.year == "2019"
    assert track.genre == "R&B/Soul"
    assert track.key == "549952578"
    assert track.source == "shazam"
    assert track.cover_url == "https://is1-ssl.mzstatic.com/image/thumb/Music/album/800x800cc.jpg"
    assert track.links["shazam"] == "https://www.shazam.com/track/549952578/blinding-lights"
    assert track.links["apple_music"] == "https://music.apple.com/gb/album/blinding-lights/1488408555?i=1488408568"


def test_parse_no_match_returns_none(load_fixture):
    assert parse_shazam_response(load_fixture("shazam_nomatch.json")) is None


def test_parse_minimal_track_uses_defaults(load_fixture):
    track = parse_shazam_response(load_fixture("shazam_minimal.json"))
    assert track.title == "Song Without Extras"
    assert track.artist == "Some Artist"
    assert track.album == ""
    assert track.cover_url == ""
    assert "apple_music" not in track.links


class FakeShazamClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.received = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def recognize(self, data):
        self.received = data
        if self.error:
            raise self.error
        return self.response


async def test_recognizer_sends_wav_bytes_and_parses_result(load_fixture):
    client = FakeShazamClient(response=load_fixture("shazam_match.json"))
    recognizer = ShazamRecognizer(client_factory=lambda: client)
    track = await recognizer.recognize(b"RIFF....")
    assert client.received == b"RIFF...."
    assert track.title == "Blinding Lights"


async def test_recognizer_wraps_client_errors():
    client = FakeShazamClient(error=OSError("network down"))
    recognizer = ShazamRecognizer(client_factory=lambda: client)
    with pytest.raises(RecognitionError, match="network down"):
        await recognizer.recognize(b"RIFF")
