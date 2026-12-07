import pytest

from songfinder.recognition.base import RecognitionError
from songfinder.recognition.models import Track
from songfinder.recognition.service import Fallback, RecognitionService, build_service

SONG = Track(title="Song", artist="Artist", source="shazam")
BACKUP_SONG = Track(title="Song", artist="Artist", source="audd")


class FakeRecognizer:
    def __init__(self, name, result=None, error=None):
        self.name = name
        self.result = result
        self.error = error
        self.calls = 0

    async def recognize(self, wav):
        self.calls += 1
        if self.error:
            raise RecognitionError(self.error)
        return self.result


class FakeSimilar:
    def __init__(self, result=None, error=None):
        self.result = result or []
        self.error = error

    async def similar(self, track, limit=10):
        if self.error:
            raise RecognitionError(self.error)
        return self.result[:limit]


def service(primary, backup, on_no_match=True, similar=None):
    return RecognitionService(primary, [Fallback(backup, on_no_match=on_no_match)], similar or FakeSimilar())


async def test_primary_match_skips_fallback():
    primary, backup = FakeRecognizer("shazam", SONG), FakeRecognizer("audd", BACKUP_SONG)
    assert await service(primary, backup).identify(b"wav", final=True) is SONG
    assert backup.calls == 0


async def test_fallback_not_used_before_final_attempt_on_plain_no_match():
    primary, backup = FakeRecognizer("shazam"), FakeRecognizer("audd", BACKUP_SONG)
    assert await service(primary, backup).identify(b"wav", final=False) is None
    assert backup.calls == 0


async def test_fallback_used_on_final_attempt_when_no_match():
    primary, backup = FakeRecognizer("shazam"), FakeRecognizer("audd", BACKUP_SONG)
    assert await service(primary, backup).identify(b"wav", final=True) is BACKUP_SONG


async def test_error_only_fallback_skipped_on_no_match_even_when_final():
    primary, backup = FakeRecognizer("shazam"), FakeRecognizer("audd", BACKUP_SONG)
    assert await service(primary, backup, on_no_match=False).identify(b"wav", final=True) is None
    assert backup.calls == 0


async def test_fallback_used_immediately_when_primary_errors():
    primary = FakeRecognizer("shazam", error="blocked")
    backup = FakeRecognizer("audd", BACKUP_SONG)
    assert await service(primary, backup, on_no_match=False).identify(b"wav", final=False) is BACKUP_SONG


async def test_raises_when_every_attempted_service_fails():
    primary = FakeRecognizer("shazam", error="blocked")
    backup = FakeRecognizer("audd", error="no quota")
    with pytest.raises(RecognitionError) as info:
        await service(primary, backup).identify(b"wav", final=True)
    assert "blocked" in str(info.value) and "no quota" in str(info.value)


async def test_no_match_from_fallback_after_primary_error_returns_none():
    primary = FakeRecognizer("shazam", error="blocked")
    backup = FakeRecognizer("audd")
    assert await service(primary, backup).identify(b"wav", final=True) is None


async def test_similar_returns_provider_tracks():
    similar = FakeSimilar(result=[BACKUP_SONG])
    svc = service(FakeRecognizer("a"), FakeRecognizer("b"), similar=similar)
    assert await svc.similar(SONG) == [BACKUP_SONG]


async def test_similar_failure_returns_empty_list():
    svc = service(FakeRecognizer("a"), FakeRecognizer("b"), similar=FakeSimilar(error="down"))
    assert await svc.similar(SONG) == []


def test_build_service_with_audd_key_uses_audd_on_no_match():
    svc = build_service(audd_token="key")
    assert svc.primary.name == "shazam"
    assert [(f.recognizer.name, f.on_no_match) for f in svc.fallbacks] == [("audd", True)]


def test_build_service_without_key_uses_audd_only_on_errors():
    svc = build_service(audd_token="")
    assert [(f.recognizer.name, f.on_no_match) for f in svc.fallbacks] == [("audd", False)]
