"""
Duplicate detection and audio file integrity validation.
"""

from typing import List, Dict
from musicfix.models import Track


class LibraryCleaner:
    """Detects library issues like duplicate tracks and file corruption."""

    @staticmethod
    def find_duplicates(tracks: List[Track]) -> Dict[str, List[Track]]:
        """
        Group tracks by exact MD5 checksum or Title+Artist signature.
        Returns a dictionary mapping duplicate keys to list of tracks.
        """
        signatures: Dict[str, List[Track]] = {}

        for track in tracks:
            if track.is_corrupted:
                continue

            # Key priority: MD5 checksum first, fallback to artist + title
            key = None
            if track.checksum_md5:
                key = f"md5:{track.checksum_md5}"
            elif track.metadata.artist and track.metadata.title:
                clean_artist = track.metadata.artist.strip().lower()
                clean_title = track.metadata.title.strip().lower()
                key = f"meta:{clean_artist}-{clean_title}"

            if key:
                signatures.setdefault(key, []).append(track)

        # Filter down to keys with more than 1 file
        return {key: item_list for key, item_list in signatures.items() if len(item_list) > 1}

    @staticmethod
    def find_corrupted_tracks(tracks: List[Track]) -> List[Track]:
        """Filter tracks marked as corrupted."""
        return [t for t in tracks if t.is_corrupted]
