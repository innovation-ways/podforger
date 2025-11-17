"""
Test Reporter

Generates test execution reports in multiple formats:
- .log: Human-readable full output
- .ctrl: Machine-readable summary (INI format)
- .json: Structured data for analysis
"""
import json
import os
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any


@dataclass
class TestResult:
    """Individual test result"""
    name: str
    status: str  # passed, failed, error, skipped
    duration: float
    error_message: Optional[str] = None
    traceback: Optional[str] = None


@dataclass
class TestRunMetadata:
    """Metadata about test run"""
    run_id: str
    timestamp: str
    duration: float
    command: str
    branch: str
    commit: str
    user: str
    python_version: str
    pytest_version: str


@dataclass
class TestRunResults:
    """Aggregated test results"""
    total: int
    passed: int
    failed: int
    errors: int
    skipped: int
    success_rate: float


@dataclass
class TestRunSummary:
    """Complete test run summary"""
    metadata: TestRunMetadata
    results: TestRunResults
    coverage: Optional[Dict[str, Any]] = None
    infrastructure: Optional[Dict[str, str]] = None
    failures: Optional[List[TestResult]] = None


class TestReporter:
    """
    Generates test execution reports in multiple formats.

    Responsibilities:
    - Write real-time logs during test execution
    - Generate structured JSON reports
    - Create machine-readable control files
    - Maintain symlink to latest run
    """

    def __init__(self, output_dir: Path):
        """
        Initialize test reporter.

        Args:
            output_dir: Base output directory (tests/output)
        """
        self.output_dir = output_dir
        self.logs_dir = output_dir / "logs"
        self.reports_dir = output_dir / "reports"
        self.summaries_dir = output_dir / "summaries"

        # Ensure directories exist
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.summaries_dir.mkdir(parents=True, exist_ok=True)

        # Current run ID (timestamp-based)
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        # File paths
        self.log_file = self.logs_dir / f"test_run_{self.run_id}.log"
        self.report_file = self.reports_dir / f"test_run_{self.run_id}.json"
        self.ctrl_file = self.summaries_dir / f"test_run_{self.run_id}.ctrl"

        # Log file handle
        self.log_handle = None

    def start(self) -> None:
        """Start logging test run"""
        self.log_handle = open(self.log_file, 'w', encoding='utf-8')
        self._write_header()

    def log(self, message: str, level: str = "INFO") -> None:
        """
        Write message to log file and stdout.

        Args:
            message: Message to log
            level: Log level (INFO, WARN, ERROR)
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {message}"

        # Write to log file
        if self.log_handle:
            self.log_handle.write(formatted + '\n')
            self.log_handle.flush()

        # Write to stdout
        print(formatted)

    def write_summary(self, summary: TestRunSummary) -> None:
        """
        Write final summary in all formats.

        Args:
            summary: Complete test run summary
        """
        self._write_log_summary(summary)
        self._write_json_report(summary)
        self._write_ctrl_file(summary)
        self._update_latest_symlink()

    def finish(self) -> None:
        """Close log file and finalize reporting"""
        if self.log_handle:
            self.log_handle.write("\n" + "="*80 + "\n")
            self.log_handle.write(f"Log file: {self.log_file}\n")
            self.log_handle.write("="*80 + "\n")
            self.log_handle.close()
            self.log_handle = None

    def _write_header(self) -> None:
        """Write log file header"""
        if not self.log_handle:
            return

        self.log_handle.write("="*80 + "\n")
        self.log_handle.write("PodForger Test Suite Execution\n")
        self.log_handle.write("="*80 + "\n")
        self.log_handle.write(f"Run ID:       {self.run_id}\n")
        self.log_handle.write(f"Started:      {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # Get git info
        try:
            branch = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True, text=True, timeout=5
            ).stdout.strip()

            commit = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                capture_output=True, text=True, timeout=5
            ).stdout.strip()

            self.log_handle.write(f"Branch:       {branch}\n")
            self.log_handle.write(f"Commit:       {commit}\n")
        except:
            pass

        self.log_handle.write("="*80 + "\n\n")
        self.log_handle.flush()

    def _write_log_summary(self, summary: TestRunSummary) -> None:
        """Write summary section to log file"""
        if not self.log_handle:
            return

        self.log_handle.write("\n" + "="*80 + "\n")
        self.log_handle.write("Test Summary\n")
        self.log_handle.write("="*80 + "\n")
        self.log_handle.write(f"Duration:     {summary.metadata.duration:.1f}s "
                              f"({self._format_duration(summary.metadata.duration)})\n")
        self.log_handle.write(f"Total:        {summary.results.total} tests\n")
        self.log_handle.write(f"Passed:       {summary.results.passed} "
                              f"({summary.results.passed/summary.results.total*100:.2f}%)\n")
        self.log_handle.write(f"Failed:       {summary.results.failed} "
                              f"({summary.results.failed/summary.results.total*100:.2f}%)\n")
        self.log_handle.write(f"Errors:       {summary.results.errors} "
                              f"({summary.results.errors/summary.results.total*100:.2f}%)\n")
        self.log_handle.write(f"Skipped:      {summary.results.skipped} "
                              f"({summary.results.skipped/summary.results.total*100:.2f}%)\n")

        if summary.coverage:
            self.log_handle.write(f"\nCoverage:     {summary.coverage.get('percent', 0):.2f}% "
                                  f"({summary.coverage.get('lines_covered', 0)}/"
                                  f"{summary.coverage.get('lines_total', 0)} lines)\n")

        exit_code = 0 if summary.results.failed == 0 and summary.results.errors == 0 else 1
        status = "SUCCESS" if exit_code == 0 else "FAILURE"
        self.log_handle.write(f"\nExit Code:    {exit_code} ({status})\n")
        self.log_handle.write("="*80 + "\n")
        self.log_handle.flush()

    def _write_json_report(self, summary: TestRunSummary) -> None:
        """Write structured JSON report"""
        report = {
            "run_id": summary.metadata.run_id,
            "timestamp": summary.metadata.timestamp,
            "duration": summary.metadata.duration,
            "command": summary.metadata.command,
            "environment": {
                "python_version": summary.metadata.python_version,
                "pytest_version": summary.metadata.pytest_version,
                "branch": summary.metadata.branch,
                "commit": summary.metadata.commit,
                "user": summary.metadata.user,
            },
            "results": {
                "total": summary.results.total,
                "passed": summary.results.passed,
                "failed": summary.results.failed,
                "errors": summary.results.errors,
                "skipped": summary.results.skipped,
                "success_rate": summary.results.success_rate,
            },
            "infrastructure": summary.infrastructure or {},
            "coverage": summary.coverage or {},
        }

        # Add failures if available
        if summary.failures:
            report["failures"] = [
                {
                    "test": f.name,
                    "status": f.status,
                    "duration": f.duration,
                    "error": f.error_message,
                    "traceback": f.traceback,
                }
                for f in summary.failures
            ]

        with open(self.report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)

    def _write_ctrl_file(self, summary: TestRunSummary) -> None:
        """Write machine-readable control file (INI format)"""
        with open(self.ctrl_file, 'w', encoding='utf-8') as f:
            # Metadata section
            f.write("[metadata]\n")
            f.write(f"run_id={summary.metadata.run_id}\n")
            f.write(f"timestamp={summary.metadata.timestamp}\n")
            f.write(f"duration={summary.metadata.duration:.1f}\n")
            f.write(f"command={summary.metadata.command}\n")
            f.write(f"branch={summary.metadata.branch}\n")
            f.write(f"commit={summary.metadata.commit}\n")
            f.write(f"user={summary.metadata.user}\n\n")

            # Environment section
            f.write("[environment]\n")
            f.write(f"python_version={summary.metadata.python_version}\n")
            f.write(f"pytest_version={summary.metadata.pytest_version}\n\n")

            # Results section
            f.write("[results]\n")
            f.write(f"total={summary.results.total}\n")
            f.write(f"passed={summary.results.passed}\n")
            f.write(f"failed={summary.results.failed}\n")
            f.write(f"errors={summary.results.errors}\n")
            f.write(f"skipped={summary.results.skipped}\n")
            f.write(f"success_rate={summary.results.success_rate:.2f}\n")

            exit_code = 0 if summary.results.failed == 0 and summary.results.errors == 0 else 1
            f.write(f"exit_code={exit_code}\n\n")

            # Coverage section
            if summary.coverage:
                f.write("[coverage]\n")
                f.write(f"lines_covered={summary.coverage.get('lines_covered', 0)}\n")
                f.write(f"lines_total={summary.coverage.get('lines_total', 0)}\n")
                f.write(f"coverage_percent={summary.coverage.get('percent', 0):.2f}\n\n")

            # Infrastructure section
            if summary.infrastructure:
                f.write("[infrastructure]\n")
                for key, value in summary.infrastructure.items():
                    f.write(f"{key}={value}\n")

    def _update_latest_symlink(self) -> None:
        """Update 'latest.ctrl' symlink to point to this run"""
        latest_link = self.summaries_dir / "latest.ctrl"

        # Remove old symlink if exists
        if latest_link.exists() or latest_link.is_symlink():
            latest_link.unlink()

        # Create new symlink
        latest_link.symlink_to(self.ctrl_file.name)

    def _format_duration(self, seconds: float) -> str:
        """Format duration as human-readable string"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds / 3600)
            minutes = int((seconds % 3600) / 60)
            return f"{hours}h {minutes}m"
