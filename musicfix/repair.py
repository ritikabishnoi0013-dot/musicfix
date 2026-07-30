"""
Metadata fetching and repair using AcoustID audio fingerprinting and MusicBrainz fallback.
Prefers English titles first, then Romanized aliases for non-Latin releases.
"""

from pathlib import Path
from typing import Optional
import musicbrainzngs
import acoustid

from musicfix.config import Config
from musicfix.models import Track, TrackMetadata
from musicfix.utils import select_english_or_romanized


class MetadataFetcher:
    """Handles AcoustID fingerprinting and MusicBrainz lookups."""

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
        """Fingerprint audio file and lookup exact match on AcoustID."""
        if not self.config.acoustid_api_key:
            return None
        try:
            results = acoustid.match(self.config.acoustid_api_key, str(path))
            for score, recording_id, title, artist in results:
                if score >= 0.75:
                    return {
                        "recording_id": recording_id,
                        "title": title,
                        "artist": artist,
                    }
        except Exception:
            pass
        return None

    def search_musicbrainz(self, query_title: str, query_artist: Optional[str] = None) -> Optional[TrackMetadata]:
        """Fallback text search on MusicBrainz with English/Romanized preference."""
        try:
            query = f'recording:"{query_title}"'
            if query_artist:
                query += f' AND artist:"{query_artist}"'

            result = musicbrainzngs.search_recordings(query=query, limit=1)
            recordings = result.get("recording-list", [])

            if not recordings:
                result = musicbrainzngs.search_recordings(title=query_title, limit=1)
                recordings = result.get("recording-list", [])

            if recordings:
                rec = recordings[0]
                rec_title = rec.get("title", "")
                aliases = rec.get("alias-list", [])
                final_title = select_english_or_romanized(rec_title, aliases)

                artist_name = rec["artist-credit"][0]["artist"]["name"] if rec.get("artist-credit") else None
                artist_aliases = rec["artist-credit"][0]["artist"].get("alias-list", []) if rec.get("artist-credit") else []
                final_artist = select_english_or_romanized(artist_name, artist_aliases) if artist_name else None
                artist_id = rec["artist-credit"][0]["artist"]["id"] if rec.get("artist-credit") else None

                album_title = None
                album_id = None
                if rec.get("release-list"):
                    raw_album = rec["release-list"][0].get("title")
                    album_title = select_english_or_romanized(raw_album) if raw_album else None
                    album_id = rec["release-list"][0].get("id")

                return TrackMetadata(
                    title=final_title,
                    artist=final_artist,
                    album=album_title,
                    musicbrainz_track_id=rec.get("id"),
                    musicbrainz_artist_id=artist_id,
                    musicbrainz_album_id=album_id,
                )
        except Exception:
            pass
        return None

    def lookup_musicbrainz_by_id(self, recording_id: str) -> Optional[TrackMetadata]:
        """Fetch exact metadata from MusicBrainz using Recording ID with English title prioritization."""
        try:
            result = musicbrainzngs.get_recording_by_id(
                recording_id, includes=["releases", "artists", "aliases"]
            )
            recording = result.get("recording", {})
            
            rec_title = recording.get("title", "")
            aliases = recording.get("alias-list", [])
            final_title = select_english_or_romanized(rec_title, aliases)

            artist_name = recording["artist-credit"][0]["artist"]["name"] if recording.get("artist-credit") else None
            artist_aliases = recording["artist-credit"][0]["artist"].get("alias-list", []) if recording.get("artist-credit") else []
            final_artist = select_english_or_romanized(artist_name, artist_aliases) if artist_name else None
            artist_id = recording["artist-credit"][0]["artist"]["id"] if recording.get("artist-credit") else None

            album = None
            album_id = None
            if recording.get("release-list"):
                release = recording["release-list"][0]
                raw_album = release.get("title")
                album = select_english_or_romanized(raw_album) if raw_album else None
                album_id = release.get("id")

            return TrackMetadata(
                title=final_title,
                artist=final_artist,
                album=album,
                musicbrainz_track_id=recording_id,
                musicbrainz_artist_id=artist_id,
                musicbrainz_album_id=album_id,
            )
        except Exception:
            return None
