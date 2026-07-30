from pathlib import Path
from click.testing import CliRunner
from musicfix.cli import main
from musicfix.report import ReportGenerator


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "musicfix" in result.output


def test_cli_scan_empty(tmp_path: Path):
    runner = CliRunner()
    result = runner.invoke(main, ["scan", "--path", str(tmp_path)])
    assert result.exit_code == 0
    assert "Total Tracks" in result.output


def test_report_generation(tmp_path: Path):
    report_file = tmp_path / "report.html"
    ReportGenerator.generate_html_report(report_file, [], {}, [])
    assert report_file.exists()
    assert "musicfix - Library Report" in report_file.read_text(encoding="utf-8")
