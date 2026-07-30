"""
Configuration settings for musicfix.
"""

from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field


class Config(BaseModel):
    """Application configuration parameters."""
    library_dir: Path = Field(default_factory=lambda: Path.home() / "Music")
    database_path: Path = Field(
        default_factory=lambda: Path.home() / ".config" / "musicfix" / "state.db"
    )
    
    # MusicBrainz & AcoustID
    acoustid_api_key: Optional[str] = None
    user_agent: str = "musicfix/0.1.0 ( https://github.com/yourusername/musicfix )"
    
    # File handling
    embed_album_art: bool = True
    download_lrc_lyrics: bool = True
    auto_rename: bool = False
    rename_pattern: str = "{artist}/{album}/{track_number:02d} - {title}.{ext}"

    def ensure_directories(self) -> None:
        """Create necessary system directories if they don't exist."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
