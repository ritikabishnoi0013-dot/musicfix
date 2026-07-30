"""
Cover art embedding and lyrics downloading utilities.
"""

from pathlib import Path
from typing import Optional
import requests
import mutagen
from mutagen.id3 import ID3, APIC, USLT
from mutagen.flac import Picture, FLAC

from musicfix.config import Config


class MediaManager:
    """Handles album art embedding and lyrics downloading."""

    def __init__(self, config: Config):
        self.config = config

    def download_cover_art(self, album_id: str) -> Optional[bytes]:
        """Fetch front cover art image bytes from Cover Art Archive by MBID."""
        url = f"https://coverartarchive.org/release/{album_id}/front"
        try:
            response = requests.get(url, headers={"User-Agent": self.config.user_agent}, timeout=10)
            if response.status_code == 200:
                return response.content
        except Exception:
            pass
        return None

    def embed_cover_art(self, audio_path: Path, image_bytes: bytes) -> bool:
        """Embed binary image data into MP3 or FLAC file."""
        if not audio_path.exists() or not image_bytes:
            return False

        ext = audio_path.suffix.lower()
        try:
            if ext == ".mp3":
                audio = ID3(audio_path)
                audio.add(
                    APIC(
                        encoding=3,  # UTF-8
                        mime="image/jpeg",
                        type=3,  # Front cover
                        desc="Cover",
                        data=image_bytes,
                    )
                )
                audio.save()
                return True
            elif ext == ".flac":
                audio = FLAC(audio_path)
                picture = Picture()
                picture.data = image_bytes
                picture.type = 3
                picture.mime = "image/jpeg"
                audio.add_picture(picture)
                audio.save()
                return True
        except Exception:
            return False
        return False

    def save_lrc_lyrics(self, audio_path: Path, lrc_text: str) -> bool:
        """Save synchronized lyrics to an adjacent .lrc file."""
        if not lrc_text:
            return False
        lrc_path = audio_path.with_suffix(".lrc")
        try:
            lrc_path.write_text(lrc_text, encoding="utf-8")
            return True
        except Exception:
            return False
