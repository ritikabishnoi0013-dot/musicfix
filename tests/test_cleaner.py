from pathlib import Path
from musicfix.models import Track, TrackMetadata
from musicfix.cleaner import LibraryCleaner
from musicfix.media import MediaManager
from musicfix.config import Config


def test_find_duplicates():
    t1 = Track(
        path=Path("/music/song1.mp3"),
        file_size_bytes=1000,
        mtime=1.0,
        checksum_md5="hash123",
    )
    t2 = Track(
        path=Path("/music/song2.mp3"),
        file_size_bytes=1000,
        mtime=1.0,
        checksum_md5="hash123",
    )
    t3 = Track(
        path=Path("/music/song3.mp3"),
        file_size_bytes=2000,
        mtime=1.0,
        checksum_md5="hash999",
    )

    duplicates = LibraryCleaner.find_duplicates([t1, t2, t3])
    assert "md5:hash123" in duplicates
    assert len(duplicates["md5:hash123"]) == 2


def test_save_lrc_lyrics(tmp_path: Path):
    media = MediaManager(Config())
    audio_file = tmp_path / "song.mp3"
    audio_file.touch()

    success = media.save_lrc_lyrics(audio_file, "[00:12.00] Line of lyric")
    assert success is True
    assert (tmp_path / "song.lrc").exists()
