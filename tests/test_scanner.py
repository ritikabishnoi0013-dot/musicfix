import pytest
from pathlib import Path
from musicfix.config import Config
from musicfix.database import Database
from musicfix.scanner import Scanner
from musicfix.utils import is_supported_audio, compute_md5


def test_is_supported_audio():
    assert is_supported_audio(Path("song.mp3")) is True
    assert is_supported_audio(Path("song.flac")) is True
    assert is_supported_audio(Path("document.pdf")) is False


def test_compute_md5(tmp_path: Path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("musicfix test content")
    md5_hash = compute_md5(test_file)
    assert len(md5_hash) == 32  # Valid MD5 length


def test_scan_empty_directory(tmp_path: Path):
    config = Config()
    scanner = Scanner(config)
    tracks = list(scanner.scan_directory(tmp_path))
    assert len(tracks) == 0


def test_scan_invalid_directory():
    config = Config()
    scanner = Scanner(config)
    with pytest.raises(ValueError):
        list(scanner.scan_directory(Path("/invalid/path/that/does/not/exist")))
