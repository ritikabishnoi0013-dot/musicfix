"""
Downloader for high-quality album cover art and synchronized/plain lyrics (.lrc).
Filters out web page headers to store clean lyrics.
"""

import re
import sys
import os
from pathlib import Path
from typing import Optional
import requests
import mutagen
from mutagen.id3 import ID3, APIC

try:
    import syncedlyrics
except ImportError:
    syncedlyrics = None

from musicfix.config import Config


def _clean_string(text: str) -> str:
    """Strip website tags, bracketed content, and noise words."""
    if not text:
        return ""
    cleaned = re.sub(r"[\(\[\{].*?[\)\]\}]", "", text)
    cleaned = re.sub(r"(?i)\s+(ft|feat)\.?\s+.*$", "", cleaned)
    cleaned = cleaned.replace("_", " ").replace("-", " ")
    return " ".join(cleaned.split())


def _clean_lrc_content(lrc_text: str) -> Optional[str]:
    """Strip web headers/metadata noise and ensure valid LRC content."""
    if not lrc_text:
        return None
    lines = lrc_text.splitlines()
    clean_lines = []
    
    for line in lines:
        # Ignore Genius page clutter headers
        if any(keyword in line for keyword in ["Contributors", "Translations", "Read More", "Lyrics"]):
            if not line.startswith("["):
                continue
        clean_lines.append(line)

    result = "\n".join(clean_lines).strip()
    return result if len(result) > 10 else None


class MediaFetcher:
    """Handles album art and lyrics fetching/embedding."""

    CAA_URL = "https://coverartarchive.org/release"
    HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()

    @staticmethod
    def fetch_lyrics(title: str, artist: str = "", album: Optional[str] = None) -> Optional[dict]:
        """Fetch lyrics silently using syncedlyrics targeting Musixmatch & Megalobiz."""
        if not syncedlyrics:
            return None

        clean_t = _clean_string(title)
        clean_a = _clean_string(artist)

        if not clean_t:
            return None

        query = f"{clean_t} {clean_a}".strip()

        old_stderr = sys.stderr
        sys.stderr = open(os.devnull, "w")

        try:
            # Query synced lyric sources first
            lrc_text = syncedlyrics.search(
                query,
                providers=["Musixmatch", "Megalobiz"],
                enhanced=False,
            )
            cleaned = _clean_lrc_content(lrc_text)
            if cleaned:
                return {"synced": cleaned, "plain": cleaned}
        except Exception:
            pass
        finally:
            sys.stderr.close()
            sys.stderr = old_stderr

        return None

    @staticmethod
    def fetch_cover_art(album_id: str) -> Optional[bytes]:
        """Fetch front cover art bytes from Cover Art Archive."""
        if not album_id:
            return None
        url = f"{MediaFetcher.CAA_URL}/{album_id}/front"
        try:
            response = requests.get(url, headers=MediaFetcher.HEADERS, timeout=5)
            if response.status_code == 200:
                return response.content
        except requests.RequestException:
            pass
        return None

    @staticmethod
    def save_lrc_file(audio_path: Path, lrc_text: str) -> Path:
        """Save lyrics to an external .lrc file next to the track."""
        lrc_path = audio_path.with_suffix(".lrc")
        lrc_path.write_text(lrc_text, encoding="utf-8")
        return lrc_path

    def save_lrc_lyrics(self, audio_path: Path, lrc_text: str) -> bool:
        """Instance method alias for test suite compatibility."""
        try:
            self.save_lrc_file(audio_path, lrc_text)
            return True
        except Exception:
            return False

    @staticmethod
    def embed_cover_art(file_path: Path, image_data: bytes) -> bool:
        """Embed cover art image directly into audio file tags."""
        try:
            audio = mutagen.File(file_path)
            if audio is None:
                return False

            if file_path.suffix.lower() == ".mp3":
                if audio.tags is None:
                    audio.add_tags()
                audio.tags.add(
                    APIC(
                        encoding=3,
                        mime="image/jpeg",
                        type=3,
                        desc="Cover",
                        data=image_data,
                    )
                )
                audio.save()
                return True
        except Exception:
            pass
        return False


MediaManager = MediaFetcher
