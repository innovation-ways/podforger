#!/usr/bin/env python3
"""
Clean up old test reports, keeping only the most recent N per scope.
Cleans JSON reports, HTML dashboards, and coverage reports.
"""
import argparse
from pathlib import Path
import re
import shutil


def cleanup_reports(
    report_dir: Path,
    dashboard_dir: Path,
    coverage_dir: Path,
    keep: int = 10
):
    """Keep only the N most recent reports per scope"""

    # Group reports by scope
    reports_by_scope = {}
    pattern = re.compile(r"test-results-(\w+(?:-\w+)?)-(\d{8}_\d{6})\.json")

    for report_file in report_dir.glob("test-results-*.json"):
        if "latest" in report_file.name:
            continue  # Skip symlinks

        match = pattern.match(report_file.name)
        if match:
            scope = match.group(1)
            timestamp = match.group(2)

            if scope not in reports_by_scope:
                reports_by_scope[scope] = []

            reports_by_scope[scope].append((timestamp, report_file))

    # Clean up old reports
    total_deleted = 0
    for scope, reports in reports_by_scope.items():
        # Sort by timestamp (newest first)
        reports.sort(reverse=True, key=lambda x: x[0])

        # Delete old reports (keep last N)
        for timestamp, report_file in reports[keep:]:
            # Delete JSON report
            print(f"Deleting: {report_file.name}")
            report_file.unlink()
            total_deleted += 1

            # Delete corresponding HTML dashboard
            dashboard_file = dashboard_dir / f"test-dashboard-{scope}-{timestamp}.html"
            if dashboard_file.exists():
                print(f"Deleting: {dashboard_file.name}")
                dashboard_file.unlink()

            # Delete corresponding coverage report
            coverage_file = coverage_dir / f"coverage-{scope}-{timestamp}"
            if coverage_file.exists() and coverage_file.is_dir():
                print(f"Deleting: {coverage_file.name}/")
                shutil.rmtree(coverage_file)

            # Delete corresponding coverage XML
            coverage_xml = coverage_dir / f"coverage-{scope}-{timestamp}.xml"
            if coverage_xml.exists():
                coverage_xml.unlink()

            # Delete corresponding coverage JSON
            coverage_json = coverage_dir / f"coverage-{scope}-{timestamp}.json"
            if coverage_json.exists():
                coverage_json.unlink()

    print(f"\n✅ Cleanup complete!")
    print(f"📊 Deleted {total_deleted} old report sets")
    print(f"📁 Kept {keep} most recent reports per scope")

    # Show what remains
    if reports_by_scope:
        print(f"\n📋 Remaining reports by scope:")
        for scope, reports in sorted(reports_by_scope.items()):
            kept_count = min(keep, len(reports))
            print(f"  {scope}: {kept_count} reports")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Clean up old test reports"
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=10,
        help="Number of reports to keep per scope (default: 10)"
    )

    args = parser.parse_args()

    base_dir = Path("/mnt/c/dev/podforger/tests/output")
    cleanup_reports(
        report_dir=base_dir / "reports",
        dashboard_dir=base_dir / "dashboards",
        coverage_dir=base_dir / "coverage",
        keep=args.keep
    )
