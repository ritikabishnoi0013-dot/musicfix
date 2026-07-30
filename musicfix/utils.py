"""
Utility functions for file handling, hashing, script detection, and title normalization.
"""

import hashlib
import re
from pathlib import Path
from typing import Optional, List, Dict, Any

SUPPORTED_EXTENSIONS = {".mp3", ".flac", ".m4a", ".ogg", ".wav", ".opus"}


def is_supported_audio(path: Path) -> bool:
    """Check if file extension is a supported audio format."""
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def compute_md5(path: Path, chunk_size: int = 65536) -> str:
    """Compute MD5 checksum for a file."""
    md5 = hashlib.md5()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                md5.update(chunk)
    except Exception:
        return ""
    return md5.hexdigest()


def contains_non_latin(text: str) -> bool:
    """Check if string contains non-Latin scripts (CJK, Cyrillic, etc.)."""
    if not text:
        return False
    pattern = re.compile(
        r"[\u3040-\u309F"  # Hiragana
        r"\u30A0-\u30FF"  # Katakana
        r"\u4E00-\u9FFF"  # CJK Ideographs
        r"\uAC00-\uD7AF"  # Hangul Syllables
        r"\u1100-\u11FF]" # Hangul Jamo
    )
    return bool(pattern.search(text))


def select_english_or_romanized(title: str, aliases: Optional[List[Dict[str, Any]]] = None) -> str:
    """
    Prefer official English names first. 
    If not available, fallback to Romanized Latin aliases, and lastly native script.
    """
    if not title:
        return title

    if not contains_non_latin(title):
        return title

    if aliases:
        # Pass 1: Look for explicit English type/locale alias
        for alias in aliases:
            if isinstance(alias, dict):
                locale = alias.get("locale", "").lower()
                name = alias.get("alias", "")
                if ("en" in locale or locale == "us" or locale == "gb") and name and not contains_non_latin(name):
                    return name

        # Pass 2: Fallback to any non-CJK / Latin script alias (Romanized)
        for alias in aliases:
            name = alias.get("alias", "") if isinstance(alias, dict) else str(alias)
            if name and not contains_non_latin(name):
                return name

    return title
