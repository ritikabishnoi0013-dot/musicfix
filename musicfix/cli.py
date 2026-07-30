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

    # Print summary table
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


if __name__ == "__main__":
    main()
