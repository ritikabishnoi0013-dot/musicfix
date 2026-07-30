"""
HTML report generator for library scans, duplicates, and corruption analysis.
"""

from pathlib import Path
from typing import List, Dict
from musicfix.models import Track


class ReportGenerator:
    """Generates standalone HTML reports for musicfix execution results."""

    @staticmethod
    def generate_html_report(
        output_path: Path,
        total_tracks: List[Track],
        duplicates: Dict[str, List[Track]],
        corrupted: List[Track],
    ) -> None:
        """Render and write an HTML summary report."""
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>musicfix Report</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; margin: 20px; background: #f8f9fa; color: #212529; }}
        h1, h2 {{ color: #0d6efd; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }}
        .stat {{ font-size: 1.5em; font-weight: bold; margin-bottom: 10px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #dee2e6; }}
        th {{ background: #f1f3f5; }}
        .badge-danger {{ color: #dc3545; font-weight: bold; }}
    </style>
</head>
<body>
    <h1>musicfix - Library Report</h1>
    
    <div class="card">
        <h2>Summary</h2>
        <p class="stat">Total Tracks Analyzed: {len(total_tracks)}</p>
        <p>Duplicate Groups: {len(duplicates)}</p>
        <p>Corrupted Files: <span class="badge-danger">{len(corrupted)}</span></p>
    </div>

    <div class="card">
        <h2>Corrupted Files</h2>
        {'<p>No corrupted files detected!</p>' if not corrupted else '<table><tr><th>Path</th><th>Reason</th></tr>' + ''.join(f'<tr><td>{t.path}</td><td>{t.corruption_reason or "Unknown"}</td></tr>' for t in corrupted) + '</table>'}
    </div>

    <div class="card">
        <h2>Duplicate Groups</h2>
        {'<p>No duplicates detected!</p>' if not duplicates else ''.join(f'<h3>Group: {key}</h3><ul>' + ''.join(f'<li>{t.path}</li>' for t in group) + '</ul>' for key, group in duplicates.items())}
    </div>
</body>
</html>
"""
        output_path.write_text(html_content, encoding="utf-8")
