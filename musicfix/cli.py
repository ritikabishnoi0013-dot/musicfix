"""
Command-line interface for musicfix with multi-threaded parallel processing.
"""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from musicfix.config import Config
from musicfix.database import Database
from musicfix.scanner import Scanner
from musicfix.cleaner import LibraryCleaner
from musicfix.report import ReportGenerator
from musicfix.repair import MetadataFetcher
from musicfix.media import MediaFetcher
from musicfix.organizer import TrackOrganizer
from musicfix.models import Track

console = Console()


@click.group()
def main():
    """musicfix: Automated music library manager, tagger, and cleaner."""
    pass


@main.command()
@click.option("--path", "-p", type=click.Path(exists=True, file_okay=False, path_type=Path), help="Directory to scan.")
@click.option("--report", "-r", type=click.Path(path_type=Path), help="Generate an HTML report file.")
def scan(path: Path, report: Path):
    """Scan music library and display summary stats."""
    config = Config()
    if path:
        config.library_dir = path

    config.ensure_directories()
    db = Database(config.database_path)
    scanner = Scanner(config, db)

    console.print(f"[bold blue]Scanning directory:[/] {config.library_dir}")
    
    tracks = list(scanner.scan_directory(config.library_dir))
    duplicates = LibraryCleaner.find_duplicates(tracks)
    corrupted = LibraryCleaner.find_corrupted_tracks(tracks)

    table = Table(title="musicfix Scan Summary")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Count", style="magenta")

    table.add_row("Total Tracks", str(len(tracks)))
    table.add_row("Duplicate Sets", str(len(duplicates)))
    table.add_row("Corrupted Files", str(len(corrupted)))

    console.print(table)

    if report:
        ReportGenerator.generate_html_report(report, tracks, duplicates, corrupted)
        console.print(f"[bold green]Report saved to:[/] {report}")


def _process_single_track(track: Track, fetcher: MetadataFetcher) -> str:
    """Processes repair via AcoustID, updates tags, embeds art, downloads lyrics, and renames file to Title-only."""
    status_messages = []
    repaired_meta = None

    # 1. AcoustID Fingerprinting Match
    acoustid_match = fetcher.lookup_acoustid(track.path)
    if acoustid_match and acoustid_match.get("recording_id"):
        repaired_meta = fetcher.lookup_musicbrainz_by_id(acoustid_match["recording_id"])
        if repaired_meta:
            status_messages.append("Audio Fingerprinted")

    # 2. Text Search Fallback
    if not repaired_meta and (not track.metadata.musicbrainz_album_id or not track.metadata.title):
        title = track.metadata.title or track.path.stem.replace("_", " ").strip()
        artist = track.metadata.artist
        repaired_meta = fetcher.search_musicbrainz(title, artist)
        if repaired_meta:
            status_messages.append("Text Matched")

    # 3. Update track metadata object
    if repaired_meta:
        if repaired_meta.title:
            track.metadata.title = repaired_meta.title
        if repaired_meta.artist:
            track.metadata.artist = repaired_meta.artist
        if repaired_meta.album:
            track.metadata.album = repaired_meta.album
        if repaired_meta.year:
            track.metadata.year = repaired_meta.year
        if repaired_meta.musicbrainz_album_id:
            track.metadata.musicbrainz_album_id = repaired_meta.musicbrainz_album_id

    # 4. Write clean tags directly to MP3 ID3 header (Artist, Album, Title stay intact)
    if track.metadata.title or track.metadata.artist:
        if TrackOrganizer.update_tags(track.path, track.metadata):
            status_messages.append("Tags Written")

    # 5. Cover Art (Primary: MusicBrainz CAA, Secondary: Game/Track Fallback Search)
    art_bytes = None
    if track.metadata.musicbrainz_album_id:
        art_bytes = MediaFetcher.fetch_cover_art(track.metadata.musicbrainz_album_id)

    if not art_bytes and (track.metadata.title or track.metadata.album):
        search_query = f"{track.metadata.artist or ''} {track.metadata.album or track.metadata.title}".strip()
        art_bytes = MediaFetcher.fetch_fallback_cover_art(search_query)
        if art_bytes:
            status_messages.append("Fallback Art Found")

    if art_bytes and MediaFetcher.embed_cover_art(track.path, art_bytes):
        status_messages.append("Art Embedded")

    # 6. Synchronized Lyrics (.lrc)
    if track.metadata.title:
        lyrics = MediaFetcher.fetch_lyrics(track.metadata.title, track.metadata.artist or "", track.metadata.album)
        if lyrics and lyrics.get("synced"):
            MediaFetcher.save_lrc_file(track.path, lyrics["synced"])
            status_messages.append("Lyrics Saved")

    # 7. Rename the physical file ONLY to "Title.mp3"
    if track.metadata.title:
        new_filename = TrackOrganizer.generate_clean_filename(track.metadata, track.path.suffix)
        new_path = track.path.parent / new_filename
        if new_path != track.path and not new_path.exists():
            try:
                track.path.rename(new_path)
                track.path = new_path
                status_messages.append("File Renamed")
            except Exception:
                pass

    if status_messages:
        return f"{track.path.name} -> {', '.join(status_messages)}"
    return f"{track.path.name} -> No match"

@main.command()
@click.option("--path", "-p", type=click.Path(exists=True, file_okay=False, path_type=Path), required=True, help="Directory to fix.")
@click.option("--key", "-k", type=str, help="AcoustID API Key for audio fingerprinting.")
@click.option("--workers", "-w", type=int, default=4, help="Number of parallel network threads.")
def fix(path: Path, key: str, workers: int):
    """Fix metadata, download high-res art, get lyrics, and rename files in parallel."""
    config = Config(library_dir=path, acoustid_api_key=key)
    fetcher = MetadataFetcher(config)
    scanner = Scanner(config)
    
    console.print(f"[bold green]Scanning tracks in:[/] {path}")
    tracks = list(scanner.scan_directory(path))
    total = len(tracks)

    console.print(f"[bold blue]Processing {total} tracks using audio fingerprinting ({workers} workers)...[/bold blue]\n")

    completed = 0
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Fingerprinting and repairing...", total=total)

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_process_single_track, track, fetcher): track for track in tracks}
            
            for future in as_completed(futures):
                try:
                    _ = future.result()
                except Exception:
                    pass
                completed += 1
                progress.update(task, advance=1)

    console.print(f"\n[bold green]Successfully finished processing {completed} tracks![/bold green]")


@main.command()
@click.option("--path", "-p", type=click.Path(exists=True, file_okay=False, path_type=Path), required=True, help="Directory to organize.")
def organize(path: Path):
    """Organize music files into Artist/Album folder structures."""
    config = Config(library_dir=path)
    scanner = Scanner(config)
    organizer = TrackOrganizer(config)

    console.print(f"[bold green]Scanning tracks to organize in:[/] {path}")
    tracks = list(scanner.scan_directory(path))

    moved = 0
    for track in tracks:
        new_path = organizer.organize_track(track)
        if new_path and new_path != track.path:
            moved += 1

    console.print(f"[bold green]Successfully organized {moved} tracks![/bold green]")


if __name__ == "__main__":
    main()
