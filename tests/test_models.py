from pathlib import Path
from musicfix.models import Track, TrackMetadata, AudioProperties
from musicfix.config import Config


def test_track_creation():
    track = Track(
        path=Path("/tmp/song.mp3"),
        file_size_bytes=1024000,
        mtime=1700000000.0,
    )
    assert track.path == Path("/tmp/song.mp3")
    assert track.is_corrupted is False
    assert track.metadata.title is None


def test_config_defaults():
    config = Config()
    assert config.embed_album_art is True
    assert "musicfix" in config.user_agent