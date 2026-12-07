import json
from datetime import datetime, timedelta

from songfinder.history import HistoryStore
from songfinder.recognition.models import Track

A = Track(title="Song A", artist="Artist")
B = Track(title="Song B", artist="Artist")
T0 = datetime(2026, 12, 7, 12, 0, 0)


def test_empty_when_file_missing(tmp_path):
    assert HistoryStore(tmp_path / "history.json").entries() == []


def test_add_puts_newest_first_and_persists(tmp_path):
    path = tmp_path / "history.json"
    store = HistoryStore(path)
    store.add(A, when=T0)
    store.add(B, when=T0 + timedelta(minutes=30))
    reloaded = HistoryStore(path).entries()
    assert [e.track.title for e in reloaded] == ["Song B", "Song A"]
    assert reloaded[0].found_at == T0 + timedelta(minutes=30)


def test_same_song_again_soon_is_not_duplicated(tmp_path):
    store = HistoryStore(tmp_path / "h.json")
    store.add(A, when=T0)
    store.add(Track(title="song a", artist="ARTIST", source="audd"), when=T0 + timedelta(minutes=3))
    entries = store.entries()
    assert len(entries) == 1
    assert entries[0].found_at == T0 + timedelta(minutes=3)


def test_same_song_much_later_is_a_new_entry(tmp_path):
    store = HistoryStore(tmp_path / "h.json")
    store.add(A, when=T0)
    store.add(A, when=T0 + timedelta(hours=2))
    assert len(store.entries()) == 2


def test_history_is_capped(tmp_path):
    store = HistoryStore(tmp_path / "h.json", max_entries=3)
    for i in range(5):
        store.add(Track(title=f"S{i}", artist="X"), when=T0 + timedelta(hours=i))
    assert [e.track.title for e in store.entries()] == ["S4", "S3", "S2"]


def test_remove_and_clear(tmp_path):
    store = HistoryStore(tmp_path / "h.json")
    store.add(A, when=T0)
    store.add(B, when=T0 + timedelta(hours=1))
    store.remove(0)
    assert [e.track.title for e in store.entries()] == ["Song A"]
    store.clear()
    assert HistoryStore(tmp_path / "h.json").entries() == []


def test_corrupt_file_starts_empty_and_keeps_a_backup(tmp_path):
    path = tmp_path / "h.json"
    path.write_text("{not json")
    store = HistoryStore(path)
    assert store.entries() == []
    assert (tmp_path / "h.json.bak").read_text() == "{not json"


def test_file_is_plain_json(tmp_path):
    path = tmp_path / "h.json"
    HistoryStore(path).add(A, when=T0)
    data = json.loads(path.read_text())
    assert data[0]["track"]["title"] == "Song A"
    assert data[0]["found_at"] == "2026-12-07T12:00:00"
