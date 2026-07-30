from unittest.mock import patch
from pathlib import Path
from musicfix.config import Config
from musicfix.repair import MetadataFetcher


def test_metadata_fetcher_init():
    config = Config()
    fetcher = MetadataFetcher(config)
    assert fetcher.config == config


def test_fingerprint_file_no_api_key():
    config = Config(acoustid_api_key=None)
    fetcher = MetadataFetcher(config)
    assert fetcher.fingerprint_file(Path("test.mp3")) is None


@patch("musicbrainzngs.get_recording_by_id")
def test_lookup_musicbrainz_by_id(mock_get_rec):
    mock_get_rec.return_value = {
        "recording": {
            "title": "Bohemian Rhapsody",
            "artist-credit": [{"artist": {"name": "Queen", "id": "artist-id-123"}}],
            "release-list": [{"title": "A Night at the Opera", "id": "release-id-456"}],
        }
    }
    
    config = Config()
    fetcher = MetadataFetcher(config)
    metadata = fetcher.lookup_musicbrainz_by_id("recording-id-789")

    assert metadata is not None
    assert metadata.title == "Bohemian Rhapsody"
    assert metadata.artist == "Queen"
    assert metadata.album == "A Night at the Opera"
    assert metadata.musicbrainz_track_id == "recording-id-789"
