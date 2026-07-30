"""
Command-line interface for musicfix.
"""

from pathlib import Path
import click
from rich.console import Console
from rich.table import Table

from musicfix.config import Config
from musicfix.database import Database
from musicfix.scanner import Scanner
from musicfix.cleaner import LibraryCleaner
from musicfix.report import ReportGenerator
from musicfix.repair import MetadataFetcher
from musicfix.media import MediaFetcher
from musicfix.organizer import TrackOrganizer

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


@main.command()
@click.option("--path", "-p", type=click.Path(exists=True, file_okay=False, path_type=Path), required=True, help="Directory to fix.")
def fix(path: Path):
    """Fix metadata, download high-res art, get lyrics, and rename files."""
    config = Config(library_dir=path)
    fetcher = MetadataFetcher(config)
    
    console.print(f"[bold green]Starting full repair on:[/] {path}")
    scanner = Scanner(config)
    tracks = list(scanner.scan_directory(path))

    fixed_count = 0
    for track in tracks:
        console.print(f"\n[cyan]Processing:[/] {track.path.name}")
        
        # 1. Fetch Lyrics if available
        if track.metadata.title and track.metadata.artist:
            lyrics = MediaFetcher.fetch_lyrics(track.metadata.title, track.metadata.artist, track.metadata.album)
            if lyrics and lyrics.get("synced"):
                MediaFetcher.save_lrc_file(track.path, lyrics["synced"])
                console.print("  [dim]✔ Saved .lrc lyrics[/dim]")

        # 2. Cover Art
        if track.metadata.musicbrainz_album_id:
            art_bytes = MediaFetcher.fetch_cover_art(track.metadata.musicbrainz_album_id)
            if art_bytes:
                MediaFetcher.embed_cover_art(track.path, art_bytes)
                console.print("  [dim]✔ Embedded high-res album art[/dim]")

        fixed_count += 1

    console.print(f"\n[bold green]Finished processing {fixed_count} tracks![/bold green]")


if __name__ == "__main__":
    main()
