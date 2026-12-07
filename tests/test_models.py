from songfinder.recognition.models import Track, search_links


def test_search_links_build_youtube_and_spotify_search_urls():
    links = search_links("Blinding Lights", "The Weeknd")
    assert links["youtube"] == "https://www.youtube.com/results?search_query=Blinding%20Lights%20The%20Weeknd"
    assert links["spotify"] == "https://open.spotify.com/search/Blinding%20Lights%20The%20Weeknd"


def test_track_always_has_search_links_even_without_provider_links():
    track = Track(title="Song", artist="Artist")
    assert track.links["youtube"].endswith("Song%20Artist")
    assert track.links["spotify"].endswith("Song%20Artist")


def test_track_keeps_provider_links_next_to_search_links():
    track = Track(title="Song", artist="Artist", links={"apple_music": "https://music.apple.com/x"})
    assert track.links["apple_music"] == "https://music.apple.com/x"
    assert "youtube" in track.links


def test_track_round_trips_through_dict():
    track = Track(
        title="Song", artist="Artist", album="Album", year="2020", genre="Pop",
        cover_url="https://img/x.jpg", key="42", source="shazam",
        links={"shazam": "https://www.shazam.com/track/42"},
    )
    assert Track.from_dict(track.to_dict()) == track


def test_track_from_dict_ignores_unknown_fields():
    track = Track.from_dict({"title": "Song", "artist": "Artist", "future_field": 1})
    assert track.title == "Song"


def test_identity_is_case_insensitive_title_and_artist():
    a = Track(title="Blinding Lights", artist="The Weeknd", key="1")
    b = Track(title="blinding lights ", artist="THE WEEKND", key="2", source="audd")
    assert a.identity == b.identity
