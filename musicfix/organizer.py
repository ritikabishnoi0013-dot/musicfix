"""
Updates track metadata tags and renames audio files on disk.
"""

from pathlib import Path
import mutagen
from mutagen.easyid3 import EasyID3
from musicfix.models import TrackMetadata


class TrackOrganizer:
    """Handles updating tags and renaming files on disk."""

    @staticmethod
    def update_tags(file_path: Path, metadata: TrackMetadata) -> bool:
        """Write official metadata tags directly to the audio file."""
        try:
            if file_path.suffix.lower() == ".mp3":
                try:
                    audio = EasyID3(file_path)
                except Exception:
                    audio = mutagen.File(file_path, easy=True)
                    audio.add_tags()

                if metadata.title:
                    audio["title"] = metadata.title
                if metadata.artist:
                    audio["artist"] = metadata.artist
                if metadata.album:
                    audio["album"] = metadata.album
                if metadata.year:
                    audio["date"] = str(metadata.year)
                if metadata.track_number:
                    audio["tracknumber"] = str(metadata.track_number)

                audio.save()
                return True
        except Exception:
            pass
        return False

    @staticmethod
    def generate_clean_filename(metadata: TrackMetadata, original_ext: str) -> str:
        """Generate official filename using ONLY the Title: 'Title.mp3'."""
        title_str = metadata.title or "Unknown Track"
        
        # Clean invalid filename characters reserved by OS filesystems
        raw_name = f"{title_str}{original_ext}"
        for char in '<>:"/\\|?*':
            raw_name = raw_name.replace(char, "_")
        return raw_name
