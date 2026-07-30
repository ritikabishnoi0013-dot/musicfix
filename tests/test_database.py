import pytest
from pathlib import Path
from musicfix.database import Database
from musicfix.models import Track, TrackMetadata


@pytest.fixture
def temp_db(tmp_path: Path) -> Database:
    db_file = tmp_path / "test_music.db"
    return Database(db_file)


def test_save_and_get_track(temp_db: Database):
    track = Track(
        path=Path("/music/song.mp3"),
        file_size_bytes=5000000,
        mtime=1700000000.0,
        metadata=TrackMetadata(title="Test Song", artist="Test Artist"),
    )
    temp_db.save_track(track)

    retrieved = temp_db.get_track(Path("/music/song.mp3"))
    assert retrieved is not None
    assert retrieved.metadata.title == "Test Song"
    assert retrieved.metadata.artist == "Test Artist"
    assert retrieved.file_size_bytes == 5000000


def test_is_unmodified(temp_db: Database):
    path = Path("/music/song.mp3")
    mtime = 1700000000.0
    size = 5000000

    track = Track(path=path, file_size_bytes=size, mtime=mtime)
    temp_db.save_track(track)

    assert temp_db.is_unmodified(path, size, mtime) is True
    assert temp_db.is_unmodified(path, size + 10, mtime) is False
    assert temp_db.is_unmodified(path, size, mtime + 5.0) is False
