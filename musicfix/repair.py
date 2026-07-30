"""
Metadata fetching and repair using MusicBrainz, AcoustID fingerprinting, and search fallbacks.
"""

from pathlib import Path
from typing import Optional
import musicbrainzngs
import acoustid

from musicfix.config import Config
from musicfix.models import Track, TrackMetadata


class MetadataFetcher:
    """Handles MusicBrainz lookups, search fallbacks, and AcoustID fingerprinting."""

    def __init__(self, config: Config):
        self.config = config
        musicbrainzngs.set_useragent(
            app="musicfix",
            version="0.1.0",
            contact="https://github.com/yourusername/musicfix",
        )

    def fingerprint_file(self, path: Path) -> Optional[str]:
        """Generate a Chromaprint audio fingerprint for a file."""
        try:
            duration, fingerprint = acoustid.fingerprint_file(str(path))
            return fingerprint
        except Exception:
            return None

    def search_musicbrainz(self, query_title: str, query_artist: Optional[str] = None) -> Optional[TrackMetadata]:
        """Search MusicBrainz by song title and artist when exact IDs are missing."""
        try:
            query = f'recording:"{query_title}"'
            if query_artist:
                query += f' AND artist:"{query_artist}"'

            result = musicbrainzngs.search_recordings(query=query, limit=1)
            recordings = result.get("recording-list", [])

            if not recordings:
                # Retry with title only if artist + title search yielded nothing
                result = musicbrainzngs.search_recordings(title=query_title, limit=1)
                recordings = result.get("recording-list", [])

            if recordings:
                rec = recordings[0]
                artist_name = rec["artist-credit"][0]["artist"]["name"] if rec.get("artist-credit") else None
                artist_id = rec["artist-credit"][0]["artist"]["id"] if rec.get("artist-credit") else None
                
                album_title = None
                album_id = None
                if rec.get("release-list"):
                    album_title = rec["release-list"][0].get("title")
                    album_id = rec["release-list"][0].get("id")

                return TrackMetadata(
                    title=rec.get("title"),
                    artist=artist_name,
                    album=album_title,
                    musicbrainz_track_id=rec.get("id"),
                    musicbrainz_artist_id=artist_id,
                    musicbrainz_album_id=album_id,
                )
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
