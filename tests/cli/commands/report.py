"""
Report Command - View test reports
"""
import json
from pathlib import Path
from datetime import datetime, timedelta
import click

from config.settings import get_output_dir


@click.group()
def report():
    """View test execution reports"""
    pass


@report.command()
def latest():
    """Show latest test run summary"""
    output_dir = get_output_dir()
    latest_ctrl = output_dir / "summaries" / "latest.ctrl"

    if not latest_ctrl.exists():
        click.secho("No test runs found", fg="yellow")
        return

    # Read ctrl file
    ctrl_data = _read_ctrl_file(latest_ctrl)

    if not ctrl_data:
        click.secho("Failed to read control file", fg="red")
        return

    # Display summary
    _display_summary(ctrl_data)


@report.command()
@click.argument('run_id')
def show(run_id: str):
    """Show specific test run summary"""
    output_dir = get_output_dir()
    ctrl_file = output_dir / "summaries" / f"test_run_{run_id}.ctrl"

    if not ctrl_file.exists():
        click.secho(f"Test run '{run_id}' not found", fg="red")
        return

    ctrl_data = _read_ctrl_file(ctrl_file)
    if ctrl_data:
        _display_summary(ctrl_data)


@report.command()
@click.option('--limit', '-n', default=10, help='Number of runs to show')
def list(limit: int):
    """List recent test runs"""
    output_dir = get_output_dir()
    summaries_dir = output_dir / "summaries"

    if not summaries_dir.exists():
        click.secho("No test runs found", fg="yellow")
        return

    # Get all ctrl files (excluding symlink)
    ctrl_files = [
        f for f in summaries_dir.glob("test_run_*.ctrl")
        if f.is_file()
    ]

    if not ctrl_files:
        click.secho("No test runs found", fg="yellow")
        return

    # Sort by modification time (newest first)
    ctrl_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)

    # Display table
    click.echo("\n" + "="*100)
    click.secho("Recent Test Runs", bold=True)
    click.echo("="*100)
    click.echo(f"{'Run ID':<18} {'Date':<20} {'Duration':<10} {'Total':<8} {'Passed':<8} {'Failed':<8} {'Rate':<10}")
    click.echo("-"*100)

    for ctrl_file in ctrl_files[:limit]:
        data = _read_ctrl_file(ctrl_file)
        if not data:
            continue

        run_id = data['metadata'].get('run_id', 'unknown')
        timestamp = data['metadata'].get('timestamp', '')
        duration = data['metadata'].get('duration', '0')
        total = data['results'].get('total', 0)
        passed = data['results'].get('passed', 0)
        failed = data['results'].get('failed', 0)
        rate = data['results'].get('success_rate', 0)

        # Format timestamp
        try:
            dt = datetime.fromtimestamp(float(timestamp))
            date_str = dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            date_str = timestamp

        # Color code the rate
        rate_str = f"{float(rate):.1f}%"
        if float(rate) >= 95:
            rate_str = click.style(rate_str, fg='green')
        elif float(rate) >= 80:
            rate_str = click.style(rate_str, fg='yellow')
        else:
            rate_str = click.style(rate_str, fg='red')

        click.echo(f"{run_id:<18} {date_str:<20} {duration+'s':<10} {total:<8} {passed:<8} {failed:<8} {rate_str}")

    click.echo("="*100 + "\n")


@report.command()
@click.option('--older-than', help='Delete reports older than (e.g., 30d, 7d)')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation')
def clean(older_than: str, force: bool):
    """Clean old test reports"""
    output_dir = get_output_dir()

    if not older_than:
        older_than = "30d"  # Default: 30 days

    # Parse duration
    try:
        days = int(older_than.rstrip('d'))
        cutoff = datetime.now() - timedelta(days=days)
    except:
        click.secho(f"Invalid duration: {older_than}", fg="red")
        return

    # Find old files
    old_files = []
    for directory in ['logs', 'reports', 'summaries']:
        dir_path = output_dir / directory
        if not dir_path.exists():
            continue

        for file in dir_path.glob("test_run_*.*"):
            if file.is_file() and datetime.fromtimestamp(file.stat().st_mtime) < cutoff:
                old_files.append(file)

    if not old_files:
        click.echo(f"No files older than {days} days")
        return

    # Show files to be deleted
    click.echo(f"\nFiles to delete (older than {days} days):")
    for file in old_files:
        click.echo(f"  - {file.relative_to(output_dir)}")

    click.echo(f"\nTotal: {len(old_files)} files")

    # Confirm
    if not force:
        if not click.confirm("\nProceed with deletion?"):
            click.echo("Aborted.")
            return

    # Delete files
    for file in old_files:
        file.unlink()

    click.secho(f"\n✓ Deleted {len(old_files)} files", fg="green")


def _read_ctrl_file(ctrl_file: Path) -> dict:
    """Read and parse ctrl file"""
    try:
        data = {
            'metadata': {},
            'environment': {},
            'results': {},
            'coverage': {},
            'infrastructure': {}
        }

        current_section = None

        with open(ctrl_file) as f:
            for line in f:
                line = line.strip()

                if not line or line.startswith('#'):
                    continue

                if line.startswith('[') and line.endswith(']'):
                    current_section = line[1:-1]
                    continue

                if '=' in line and current_section:
                    key, value = line.split('=', 1)
                    data[current_section][key] = value

        return data
    except Exception as e:
        return None


def _display_summary(data: dict):
    """Display test run summary"""
    metadata = data.get('metadata', {})
    results = data.get('results', {})
    coverage = data.get('coverage', {})

    click.echo("\n" + "="*60)
    click.secho("Test Run Summary", bold=True)
    click.echo("="*60)

    # Metadata
    click.echo(f"Run ID:       {metadata.get('run_id', 'unknown')}")
    click.echo(f"Branch:       {metadata.get('branch', 'unknown')}")
    click.echo(f"Commit:       {metadata.get('commit', 'unknown')}")
    click.echo(f"Duration:     {metadata.get('duration', '0')}s")

    # Results
    click.echo(f"\nTotal:        {results.get('total', 0)} tests")

    passed = int(results.get('passed', 0))
    failed = int(results.get('failed', 0))
    errors = int(results.get('errors', 0))
    rate = float(results.get('success_rate', 0))

    if passed > 0:
        click.secho(f"Passed:       {passed} ({rate:.1f}%)", fg='green')
    if failed > 0:
        click.secho(f"Failed:       {failed}", fg='red')
    if errors > 0:
        click.secho(f"Errors:       {errors}", fg='red')

    # Coverage
    if coverage:
        percent = float(coverage.get('coverage_percent', 0))
        color = 'green' if percent >= 80 else 'yellow' if percent >= 60 else 'red'
        click.secho(f"\nCoverage:     {percent:.2f}%", fg=color)

    # Status
    exit_code = int(results.get('exit_code', 1))
    if exit_code == 0:
        click.secho("\n✅ All tests passed", fg='green', bold=True)
    else:
        click.secho("\n❌ Some tests failed", fg='red', bold=True)

    click.echo("="*60 + "\n")
