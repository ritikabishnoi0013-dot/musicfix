"""
SQLite database operations for incremental library scanning and state tracking.
"""

import sqlite3
from pathlib import Path
from typing import Optional
from musicfix.models import Track, TrackMetadata, AudioProperties


class Database:
    """Handles persistent state in SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Create tables if they do not exist."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tracks (
                    path TEXT PRIMARY KEY,
                    file_size INTEGER NOT NULL,
                    mtime REAL NOT NULL,
                    checksum_md5 TEXT,
                    fingerprint TEXT,
                    is_corrupted INTEGER DEFAULT 0,
                    corruption_reason TEXT,
                    
                    title TEXT,
                    artist TEXT,
                    album TEXT,
                    album_artist TEXT,
                    track_number INTEGER,
                    total_tracks INTEGER,
                    disc_number INTEGER,
                    genre TEXT,
                    year INTEGER,
                    musicbrainz_track_id TEXT,
                    musicbrainz_artist_id TEXT,
                    musicbrainz_album_id TEXT,
                    has_cover_art INTEGER DEFAULT 0,
                    has_embedded_lyrics INTEGER DEFAULT 0,
                    has_lrc_file INTEGER DEFAULT 0,
                    
                    duration_seconds REAL DEFAULT 0,
                    bitrate_kbps INTEGER DEFAULT 0,
                    sample_rate_hz INTEGER DEFAULT 0,
                    channels INTEGER DEFAULT 2,
                    format TEXT DEFAULT ''
                )
            """)
            conn.commit()

    def save_track(self, track: Track) -> None:
        """Insert or replace a track in the database."""
        sql = """
            INSERT OR REPLACE INTO tracks (
                path, file_size, mtime, checksum_md5, fingerprint, is_corrupted, corruption_reason,
                title, artist, album, album_artist, track_number, total_tracks, disc_number,
                genre, year, musicbrainz_track_id, musicbrainz_artist_id, musicbrainz_album_id,
                has_cover_art, has_embedded_lyrics, has_lrc_file,
                duration_seconds, bitrate_kbps, sample_rate_hz, channels, format
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?, ?, ?
            )
        """
        params = (
            str(track.path), track.file_size_bytes, track.mtime, track.checksum_md5,
            track.fingerprint_chromaprint, int(track.is_corrupted), track.corruption_reason,
            track.metadata.title, track.metadata.artist, track.metadata.album,
            track.metadata.album_artist, track.metadata.track_number, track.metadata.total_tracks,
            track.metadata.disc_number, track.metadata.genre, track.metadata.year,
            track.metadata.musicbrainz_track_id, track.metadata.musicbrainz_artist_id,
            track.metadata.musicbrainz_album_id, int(track.metadata.has_cover_art),
            int(track.metadata.has_embedded_lyrics), int(track.metadata.has_lrc_file),
            track.audio_properties.duration_seconds, track.audio_properties.bitrate_kbps,
            track.audio_properties.sample_rate_hz, track.audio_properties.channels,
            track.audio_properties.format
        )
        with self._get_connection() as conn:
            conn.execute(sql, params)
            conn.commit()

    def get_track(self, path: Path) -> Optional[Track]:
        """Retrieve a track by path."""
        sql = "SELECT * FROM tracks WHERE path = ?"
        with self._get_connection() as conn:
            cursor = conn.execute(sql, (str(path),))
            row = cursor.fetchone()
            if not row:
                return None
            return self._row_to_track(row)

    def is_unmodified(self, path: Path, file_size: int, mtime: float) -> bool:
        """Check if a file's size and mtime match what is already recorded."""
        sql = "SELECT file_size, mtime FROM tracks WHERE path = ?"
        with self._get_connection() as conn:
            cursor = conn.execute(sql, (str(path),))
            row = cursor.fetchone()
            if row and row["file_size"] == file_size and abs(row["mtime"] - mtime) < 1e-4:
                return True
        return False

    def _row_to_track(self, row: sqlite3.Row) -> Track:
        metadata = TrackMetadata(
            title=row["title"],
            artist=row["artist"],
            album=row["album"],
            album_artist=row["album_artist"],
            track_number=row["track_number"],
            total_tracks=row["total_tracks"],
            disc_number=row["disc_number"],
            genre=row["genre"],
            year=row["year"],
            musicbrainz_track_id=row["musicbrainz_track_id"],
            musicbrainz_artist_id=row["musicbrainz_artist_id"],
            musicbrainz_album_id=row["musicbrainz_album_id"],
            has_cover_art=bool(row["has_cover_art"]),
            has_embedded_lyrics=bool(row["has_embedded_lyrics"]),
            has_lrc_file=bool(row["has_lrc_file"]),
        )
        audio_props = AudioProperties(
            duration_seconds=row["duration_seconds"],
            bitrate_kbps=row["bitrate_kbps"],
            sample_rate_hz=row["sample_rate_hz"],
            channels=row["channels"],
            format=row["format"],
        )
        return Track(
            path=Path(row["path"]),
            file_size_bytes=row["file_size"],
            mtime=row["mtime"],
            checksum_md5=row["checksum_md5"],
            fingerprint_chromaprint=row["fingerprint"],
            is_corrupted=bool(row["is_corrupted"]),
            corruption_reason=row["corruption_reason"],
            metadata=metadata,
            audio_properties=audio_props,
        )