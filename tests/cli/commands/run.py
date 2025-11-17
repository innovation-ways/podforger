"""
Run Command - Execute test suites
"""
import asyncio
import sys
import subprocess
import time
from pathlib import Path
import click

from config.settings import get_database_url, get_backend_path, get_output_dir
from infrastructure.database_manager import get_test_db_manager
from infrastructure.reporter import TestReporter, TestRunMetadata, TestRunResults, TestRunSummary


@click.command()
@click.argument('suite', default='all', type=click.Choice([
    'all', 'integration', 'unit', 'backend', 'tts', 'e2e'
]))
@click.option('--parallel', '-p', is_flag=True, help='Run tests in parallel')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.option('--coverage', '-c', is_flag=True, help='Generate coverage report')
@click.option('--failfast', '-x', is_flag=True, help='Stop on first failure')
def run(suite: str, parallel: bool, verbose: bool, coverage: bool, failfast: bool):
    """
    Run test suite.

    SUITE options:
      all          - Run all tests (default)
      integration  - Run integration tests only
      unit         - Run unit tests only
      backend      - Run backend tests
      tts          - Run TTS service tests
      e2e          - Run end-to-end tests
    """
    click.echo("🧪 PodForger Test Suite\n")

    # Initialize reporter
    reporter = TestReporter(get_output_dir())
    reporter.start()

    try:
        # Run pre-flight validation
        reporter.log("🔍 Validating Test Infrastructure")
        reporter.log("=" * 60)

        db_manager = get_test_db_manager(
            database_url=get_database_url(),
            backend_path=get_backend_path()
        )

        status = asyncio.run(db_manager.get_status())

        # Print validation results
        for check_name, (success, message) in status.items():
            if check_name == "healthy":
                continue
            reporter.log(message)

        reporter.log("")

        # Fail fast if infrastructure not ready
        if not status["healthy"][0]:
            reporter.log("=" * 60)
            reporter.log("❌ TEST INFRASTRUCTURE NOT READY")
            reporter.log("=" * 60)
            reporter.log("\nPlease fix the issues above before running tests.\n")
            reporter.log("Quick fixes:")
            reporter.log("  • Database connection failed? Check PostgreSQL is running")
            reporter.log("  • Migrations out of date?    Run: podtest db migrate")
            reporter.log("  • Tables missing?            Run: podtest db rebuild")
            reporter.finish()
            sys.exit(1)

        reporter.log("=" * 60)
        reporter.log("✅ Infrastructure Ready - Starting Tests")
        reporter.log("=" * 60)
        reporter.log("")

        # Build pytest command
        backend_path = get_backend_path()
        pytest_cmd = [str(backend_path / ".venv" / "bin" / "pytest")]

        # Determine test path based on suite
        if suite == 'all':
            test_path = "tests/"
        elif suite == 'integration':
            test_path = "tests/integration/"
        elif suite == 'unit':
            test_path = "tests/unit/"
        elif suite == 'backend':
            test_path = "tests/"
        elif suite == 'tts':
            test_path = "../tts-service/tests/" if Path("../tts-service/tests").exists() else None
        elif suite == 'e2e':
            test_path = "tests/e2e/" if Path(backend_path / "tests/e2e").exists() else None
        else:
            test_path = "tests/"

        if test_path is None:
            click.secho(f"❌ Test suite '{suite}' not found", fg="red")
            reporter.finish()
            sys.exit(1)

        pytest_cmd.append(test_path)

        # Add options
        pytest_cmd.extend([
            "-v" if verbose else "-q",
            "--tb=short",
        ])

        if coverage:
            pytest_cmd.extend([
                "--cov=app",
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "--cov-report=json:coverage.json",
            ])

        if parallel:
            pytest_cmd.extend(["-n", "auto"])

        if failfast:
            pytest_cmd.append("-x")

        # Always generate JSON report
        pytest_cmd.extend([
            "--json-report",
            f"--json-report-file={get_output_dir() / 'reports' / f'pytest_{reporter.run_id}.json'}"
        ])

        # Log command
        reporter.log(f"Running: {' '.join(pytest_cmd[1:])}")  # Skip pytest path
        reporter.log("")

        # Run tests
        start_time = time.time()

        process = subprocess.Popen(
            pytest_cmd,
            cwd=str(backend_path),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        # Stream output to both console and log file
        for line in iter(process.stdout.readline, ''):
            if line:
                # Write to log file (without timestamp)
                if reporter.log_handle:
                    reporter.log_handle.write(line)
                    reporter.log_handle.flush()
                # Print to console
                print(line, end='')

        process.wait()
        duration = time.time() - start_time

        # Parse results from pytest JSON report
        pytest_report_file = get_output_dir() / 'reports' / f'pytest_{reporter.run_id}.json'
        results = _parse_pytest_results(pytest_report_file, process.returncode, duration)

        # Create summary
        summary = TestRunSummary(
            metadata=TestRunMetadata(
                run_id=reporter.run_id,
                timestamp=reporter.log_file.stat().st_mtime,
                duration=duration,
                command=f"podtest run {suite}",
                branch=_get_git_branch(),
                commit=_get_git_commit(),
                user=_get_current_user(),
                python_version=_get_python_version(),
                pytest_version=_get_pytest_version(),
            ),
            results=results,
            infrastructure={
                "db_connection": "success" if status["connection"][0] else "failed",
                "db_migrations": "success" if status["migrations"][0] else "failed",
                "db_tables": str(18),  # Expected tables
            }
        )

        # Add coverage if available
        if coverage:
            coverage_data = _parse_coverage_data(backend_path / "coverage.json")
            if coverage_data:
                summary.coverage = coverage_data

        # Write final summary
        reporter.write_summary(summary)

        # Print summary to console
        _print_summary(summary)

        reporter.finish()

        # Exit with pytest's exit code
        sys.exit(process.returncode)

    except KeyboardInterrupt:
        reporter.log("\n\n❌ Test run interrupted by user")
        reporter.finish()
        sys.exit(130)
    except Exception as e:
        reporter.log(f"\n\n❌ Test run failed: {str(e)}")
        reporter.finish()
        sys.exit(1)


def _parse_pytest_results(report_file: Path, exit_code: int, duration: float) -> TestRunResults:
    """Parse pytest JSON report"""
    import json

    try:
        with open(report_file) as f:
            data = json.load(f)

        summary = data.get('summary', {})
        total = summary.get('total', 0)
        passed = summary.get('passed', 0)
        failed = summary.get('failed', 0)
        errors = summary.get('error', 0)
        skipped = summary.get('skipped', 0)

        success_rate = (passed / total * 100) if total > 0 else 0

        return TestRunResults(
            total=total,
            passed=passed,
            failed=failed,
            errors=errors,
            skipped=skipped,
            success_rate=success_rate
        )
    except Exception:
        # Fallback: estimate from exit code
        return TestRunResults(
            total=0,
            passed=0 if exit_code != 0 else 1,
            failed=1 if exit_code != 0 else 0,
            errors=0,
            skipped=0,
            success_rate=0 if exit_code != 0 else 100
        )


def _parse_coverage_data(coverage_file: Path) -> dict:
    """Parse coverage JSON data"""
    import json

    try:
        with open(coverage_file) as f:
            data = json.load(f)

        totals = data.get('totals', {})
        return {
            "percent": totals.get('percent_covered', 0),
            "lines_covered": totals.get('covered_lines', 0),
            "lines_total": totals.get('num_statements', 0),
        }
    except Exception:
        return None


def _print_summary(summary: TestRunSummary):
    """Print summary to console"""
    click.echo("\n" + "="*80)
    click.secho("Test Summary", bold=True)
    click.echo("="*80)

    click.echo(f"Duration:     {summary.metadata.duration:.1f}s")
    click.echo(f"Total:        {summary.results.total} tests")

    # Color-code results
    if summary.results.passed > 0:
        click.secho(f"Passed:       {summary.results.passed} "
                    f"({summary.results.success_rate:.2f}%)", fg="green")

    if summary.results.failed > 0:
        click.secho(f"Failed:       {summary.results.failed}", fg="red")

    if summary.results.errors > 0:
        click.secho(f"Errors:       {summary.results.errors}", fg="red")

    if summary.results.skipped > 0:
        click.secho(f"Skipped:      {summary.results.skipped}", fg="yellow")

    if summary.coverage:
        percent = summary.coverage['percent']
        color = "green" if percent >= 80 else "yellow" if percent >= 60 else "red"
        click.secho(f"\nCoverage:     {percent:.2f}%", fg=color)

    # Overall status
    exit_code = 0 if summary.results.failed == 0 and summary.results.errors == 0 else 1
    if exit_code == 0:
        click.secho(f"\n✅ All tests passed!", fg="green", bold=True)
    else:
        click.secho(f"\n❌ Some tests failed", fg="red", bold=True)

    click.echo("="*80)


def _get_git_branch() -> str:
    """Get current git branch"""
    try:
        return subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5
        ).stdout.strip()
    except:
        return "unknown"


def _get_git_commit() -> str:
    """Get current git commit"""
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5
        ).stdout.strip()
    except:
        return "unknown"


def _get_current_user() -> str:
    """Get current user"""
    import os
    return os.getenv("USER", "unknown")


def _get_python_version() -> str:
    """Get Python version"""
    import platform
    return platform.python_version()


def _get_pytest_version() -> str:
    """Get pytest version"""
    try:
        import pytest
        return pytest.__version__
    except:
        return "unknown"
