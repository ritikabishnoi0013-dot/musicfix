"""
Metadata fetching and repair using MusicBrainz and AcoustID fingerprinting.
"""

from pathlib import Path
from typing import Optional
import musicbrainzngs
import acoustid

from musicfix.config import Config
from musicfix.models import Track, TrackMetadata


class MetadataFetcher:
    """Handles MusicBrainz lookups and AcoustID audio fingerprinting."""

    def __init__(self, config: Config):
        self.config = config
        musicbrainzngs.set_useragent(
            app="musicfix",
            version="0.1.0",
            contact="https://github.com/yourusername/musicfix",
        )

    def fingerprint_file(self, path: Path) -> Optional[str]:
        """Generate a Chromaprint audio fingerprint for a file."""
        if not self.config.acoustid_api_key:
            return None
        try:
            duration, fingerprint = acoustid.fingerprint_file(str(path))
            return fingerprint
        except Exception:
            return None

    def lookup_acoustid(self, path: Path) -> Optional[dict]:
        """Lookup metadata on AcoustID using audio fingerprinting."""
        if not self.config.acoustid_api_key:
            return None
        try:
            results = acoustid.match(self.config.acoustid_api_key, str(path))
            for score, recording_id, title, artist in results:
                if score >= 0.8:  # 80% confidence threshold
                    return {
                        "musicbrainz_track_id": recording_id,
                        "title": title,
                        "artist": artist,
                    }
        except Exception:
            pass
        return None

    def lookup_musicbrainz_by_id(self, recording_id: str) -> Optional[TrackMetadata]:
        """Fetch detailed track metadata from MusicBrainz using a Recording ID."""
        try:
            result = musicbrainzngs.get_recording_by_id(
                recording_id, includes=["releases", "artists"]
            )
            recording = result.get("recording", {})
            
            artist = recording["artist-credit"][0]["artist"]["name"] if recording.get("artist-credit") else None
            artist_id = recording["artist-credit"][0]["artist"]["id"] if recording.get("artist-credit") else None
            
            album = None
            album_id = None
            if recording.get("release-list"):
                release = recording["release-list"][0]
                album = release.get("title")
                album_id = release.get("id")

            return TrackMetadata(
                title=recording.get("title"),
                artist=artist,
                album=album,
                musicbrainz_track_id=recording_id,
                musicbrainz_artist_id=artist_id,
                musicbrainz_album_id=album_id,
            )
        except Exception:
            return None
