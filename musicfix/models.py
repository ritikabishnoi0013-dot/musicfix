"""
Data models for track metadata, audio analysis, and file attributes.
"""

from pathlib import Path
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AudioProperties(BaseModel):
    """Stores physical characteristics of an audio file."""
    duration_seconds: float = 0.0
    bitrate_kbps: int = 0
    sample_rate_hz: int = 0
    channels: int = 2
    format: str = ""  # e.g., 'MP3', 'FLAC'


class TrackMetadata(BaseModel):
    """Represents music tags extracted or repaired for a file."""
    title: Optional[str] = None
    artist: Optional[str] = None
    album: Optional[str] = None
    album_artist: Optional[str] = None
    track_number: Optional[int] = None
    total_tracks: Optional[int] = None
    disc_number: Optional[int] = None
    genre: Optional[str] = None
    year: Optional[int] = None
    musicbrainz_track_id: Optional[str] = None
    musicbrainz_artist_id: Optional[str] = None
    musicbrainz_album_id: Optional[str] = None
    has_cover_art: bool = False
    has_embedded_lyrics: bool = False
    has_lrc_file: bool = False


class Track(BaseModel):
    """Main object representing a single track in the library."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    path: Path
    file_size_bytes: int
    mtime: float  # Last modified timestamp
    checksum_md5: Optional[str] = None
    fingerprint_chromaprint: Optional[str] = None
    is_corrupted: bool = False
    corruption_reason: Optional[str] = None
    
    metadata: TrackMetadata = Field(default_factory=TrackMetadata)
    audio_properties: AudioProperties = Field(default_factory=AudioProperties)
