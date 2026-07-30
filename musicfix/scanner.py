"""
Directory scanner and audio metadata extractor using Mutagen.
"""

from pathlib import Path
from typing import Iterator, Optional
import mutagen

from musicfix.config import Config
from musicfix.database import Database
from musicfix.models import Track, TrackMetadata, AudioProperties
from musicfix.utils import is_supported_audio, compute_md5


class Scanner:
    """Scans directories for music files and reads metadata."""

    def __init__(self, config: Config, db: Optional[Database] = None):
        self.config = config
        self.db = db

    def scan_directory(self, directory: Path, force_rescan: bool = False) -> Iterator[Track]:
        """
        Recursively walk directory yielding Track instances.
        Skips unmodified files if database is present and force_rescan is False.
        """
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"Invalid directory path: {directory}")

        for file_path in directory.rglob("*"):
            if not file_path.is_file() or not is_supported_audio(file_path):
                continue

            stat = file_path.stat()
            file_size = stat.st_size
            mtime = stat.st_mtime

            # Incremental check: return existing DB entry if unmodified
            if not force_rescan and self.db and self.db.is_unmodified(file_path, file_size, mtime):
                cached_track = self.db.get_track(file_path)
                if cached_track:
                    yield cached_track
                    continue

            track = self.parse_file(file_path, file_size, mtime)
            if self.db:
                self.db.save_track(track)
            yield track

    def parse_file(self, path: Path, file_size: int, mtime: float) -> Track:
        """Parse metadata and audio properties from a single audio file."""
        track = Track(path=path, file_size_bytes=file_size, mtime=mtime)

        try:
            audio = mutagen.File(path, easy=True)
            if audio is None:
                track.is_corrupted = True
                track.corruption_reason = "Mutagen could not read audio file header"
                return track

            # Fill Audio Properties
            if hasattr(audio, "info") and audio.info:
                track.audio_properties = AudioProperties(
                    duration_seconds=getattr(audio.info, "length", 0.0),
                    bitrate_kbps=int(getattr(audio.info, "bitrate", 0) / 1000),
                    sample_rate_hz=getattr(audio.info, "sample_rate", 0),
                    channels=getattr(audio.info, "channels", 2),
                    format=path.suffix.lstrip(".").upper(),
                )

            # Extract tags (EasyMutagen gives list values)
            def get_tag(key: str) -> Optional[str]:
                val = audio.get(key)
                return val[0] if val else None

            def get_int_tag(key: str) -> Optional[int]:
                val = get_tag(key)
                if val:
                    try:
                        return int(val.split("/")[0])
                    except (ValueError, AttributeError):
                        return None
                return None

            track.metadata = TrackMetadata(
                title=get_tag("title"),
                artist=get_tag("artist"),
                album=get_tag("album"),
                album_artist=get_tag("albumartist"),
                track_number=get_int_tag("tracknumber"),
                total_tracks=get_int_tag("totaltracks"),
                disc_number=get_int_tag("discnumber"),
                genre=get_tag("genre"),
                year=get_int_tag("date"),
            )

            # Check for associated .lrc lyrics file
            lrc_path = path.with_suffix(".lrc")
            track.metadata.has_lrc_file = lrc_path.exists()

        except Exception as err:
            track.is_corrupted = True
            track.corruption_reason = str(err)

        return track
