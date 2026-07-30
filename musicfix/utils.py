"""
Utility functions for file hashing, file type checking, and path manipulation.
"""

import hashlib
from pathlib import Path
from typing import Set

SUPPORTED_EXTENSIONS: Set[str] = {
    ".mp3",
    ".flac",
    ".m4a",
    ".aac",
    ".ogg",
    ".opus",
    ".wav",
}


def is_supported_audio(path: Path) -> bool:
    """Check if the given path has a supported audio file extension."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def compute_md5(path: Path, chunk_size: int = 65536) -> str:
    """Compute MD5 checksum of a file efficiently using streaming chunks."""
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()
