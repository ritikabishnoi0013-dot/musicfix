"""
Downloader for high-quality album cover art and synchronized lyrics (.lrc).
"""

from pathlib import Path
from typing import Optional
import requests
import mutagen
from mutagen.id3 import ID3, APIC, USLT

from musicfix.config import Config


class MediaFetcher:
    """Handles album art and lyrics fetching/embedding."""

    LRCLIB_URL = "https://lrclib.net/api/get"
    CAA_URL = "https://coverartarchive.org/release"

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()

    @staticmethod
    def fetch_cover_art(mb_album_id: str) -> Optional[bytes]:
        """Fetch high-quality cover art from Cover Art Archive."""
        if not mb_album_id:
            return None
        url = f"{MediaFetcher.CAA_URL}/{mb_album_id}/front"
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return response.content
        except requests.RequestException:
            pass
        return None

    @staticmethod
    def fetch_lyrics(title: str, artist: str, album: Optional[str] = None) -> Optional[dict]:
        """Fetch synchronized (.lrc) and plain lyrics from LRCLIB API."""
        params = {"track_name": title, "artist_name": artist}
        if album:
            params["album_name"] = album
        try:
            response = requests.get(MediaFetcher.LRCLIB_URL, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return {
                    "synced": data.get("syncedLyrics"),
                    "plain": data.get("plainLyrics"),
                }
        except requests.RequestException:
            pass
        return None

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
                        type=3,  # Front cover
                        desc="Cover",
                        data=image_data,
                    )
                )
                audio.save()
                return True
        except Exception:
            pass
        return False

    @staticmethod
    def save_lrc_file(audio_path: Path, lrc_text: str) -> Path:
        """Save synchronized lyrics to an external .lrc file next to the track."""
        lrc_path = audio_path.with_suffix(".lrc")
        lrc_path.write_text(lrc_text, encoding="utf-8")
        return lrc_path

    def save_lrc_lyrics(self, audio_path: Path, lrc_text: str) -> bool:
        """Instance method expected by test suite and cleaner module."""
        try:
            self.save_lrc_file(audio_path, lrc_text)
            return True
        except Exception:
            return False


# Alias for backward compatibility
MediaManager = MediaFetcher
