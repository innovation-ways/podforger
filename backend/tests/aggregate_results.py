#!/usr/bin/env python3
"""
Test Result Aggregator for Parallel Test Execution

Combines JSON test reports from multiple pytest workers into a single
unified report with aggregated statistics and failure summaries.

Usage:
    python tests/aggregate_results.py

Reads:
    test-results/worker-1-report.json
    test-results/worker-2-report.json
    test-results/worker-3-report.json
    test-results/worker-4-report.json

Outputs:
    test-results/combined_report.json

Exit Codes:
    0: All tests passed
    1: One or more tests failed
    2: Error reading/processing reports
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any


def read_worker_report(worker_num: int, results_dir: Path) -> Dict[str, Any]:
    """
    Read JSON report from a specific worker.

    Args:
        worker_num: Worker number (1-4)
        results_dir: Directory containing test results

    Returns:
        Parsed JSON report dictionary

    Raises:
        FileNotFoundError: If worker report doesn't exist
        json.JSONDecodeError: If report is invalid JSON
    """
    report_path = results_dir / f"worker-{worker_num}-report.json"

    if not report_path.exists():
        raise FileNotFoundError(f"Worker {worker_num} report not found: {report_path}")

    with open(report_path, "r") as f:
        return json.load(f)


def aggregate_reports(worker_reports: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Aggregate multiple worker reports into a single combined report.

    Args:
        worker_reports: List of parsed JSON reports from workers

    Returns:
        Combined report with aggregated statistics
    """
    combined = {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "errors": 0,
        "duration": 0.0,
        "workers": len(worker_reports),
        "failures": [],
        "errors_list": [],
    }

    for i, report in enumerate(worker_reports, 1):
        summary = report.get("summary", {})

        # Aggregate counts
        combined["total"] += summary.get("total", 0) or summary.get("collected", 0)
        combined["passed"] += summary.get("passed", 0)
        combined["failed"] += summary.get("failed", 0)
        combined["skipped"] += summary.get("skipped", 0)

        # Duration (max of all workers since they run in parallel)
        worker_duration = summary.get("duration", 0.0) or report.get("duration", 0.0)
        combined["duration"] = max(combined["duration"], worker_duration)

        # Collect failures
        for test in report.get("tests", []):
            outcome = test.get("outcome", "")

            if outcome == "failed":
                failure_info = {
                    "worker": i,
                    "nodeid": test.get("nodeid", "unknown"),
                    "location": test.get("location", []),
                    "duration": test.get("duration", 0.0),
                    "error_message": "",
                }

                # Extract error message from call longrepr
                call_info = test.get("call", {})
                longrepr = call_info.get("longrepr", "")
                if longrepr:
                    # Take first 500 chars of error message
                    failure_info["error_message"] = str(longrepr)[:500]

                combined["failures"].append(failure_info)

            elif outcome == "error":
                combined["errors"] += 1
                error_info = {
                    "worker": i,
                    "nodeid": test.get("nodeid", "unknown"),
                    "location": test.get("location", []),
                }
                combined["errors_list"].append(error_info)

    return combined


def print_summary(combined: Dict[str, Any]) -> None:
    """
    Print human-readable summary to stdout.

    Args:
        combined: Aggregated test results
    """
    print("\n" + "=" * 80)
    print("PARALLEL TEST EXECUTION SUMMARY")
    print("=" * 80)
    print(f"\nWorkers: {combined['workers']}")
    print(f"Total Tests: {combined['total']}")
    print(
        f"Passed: {combined['passed']} ({combined['passed'] / max(combined['total'], 1) * 100:.1f}%)"
    )
    print(f"Failed: {combined['failed']}")
    print(f"Skipped: {combined['skipped']}")
    print(f"Errors: {combined['errors']}")
    print(f"Duration: {combined['duration']:.2f}s")

    if combined["failures"]:
        print(f"\n{'=' * 80}")
        print(f"FAILURES ({len(combined['failures'])})")
        print("=" * 80)

        for i, failure in enumerate(combined["failures"], 1):
            print(f"\n{i}. Worker {failure['worker']}: {failure['nodeid']}")
            if failure["error_message"]:
                # Print first line of error
                first_line = failure["error_message"].split("\n")[0]
                print(f"   Error: {first_line}")

    if combined["errors_list"]:
        print(f"\n{'=' * 80}")
        print(f"ERRORS ({len(combined['errors_list'])})")
        print("=" * 80)

        for i, error in enumerate(combined["errors_list"], 1):
            print(f"{i}. Worker {error['worker']}: {error['nodeid']}")

    print("\n" + "=" * 80)


def main() -> int:
    """
    Main entry point for test result aggregation.

    Returns:
        Exit code (0 for success, 1 for failures, 2 for errors)
    """
    # Determine results directory
    script_dir = Path(__file__).parent
    results_dir = script_dir.parent / "test-results"

    if not results_dir.exists():
        print(f"Error: Results directory not found: {results_dir}", file=sys.stderr)
        return 2

    try:
        # Read reports from all 4 workers
        print("Reading worker reports...")
        worker_reports = []

        for worker_num in range(1, 5):
            try:
                report = read_worker_report(worker_num, results_dir)
                worker_reports.append(report)
                print(f"  ✓ Worker {worker_num} report loaded")
            except FileNotFoundError as e:
                print(f"  ✗ {e}", file=sys.stderr)
                return 2
            except json.JSONDecodeError as e:
                print(f"  ✗ Worker {worker_num} report invalid: {e}", file=sys.stderr)
                return 2

        # Aggregate all reports
        print("\nAggregating results...")
        combined = aggregate_reports(worker_reports)

        # Write combined report
        output_path = results_dir / "combined_report.json"
        with open(output_path, "w") as f:
            json.dump(combined, f, indent=2)
        print(f"  ✓ Combined report written to: {output_path}")

        # Print summary
        print_summary(combined)

        # Exit with appropriate code
        if combined["failed"] > 0 or combined["errors"] > 0:
            print("\n❌ Tests FAILED")
            return 1
        else:
            print("\n✅ All tests PASSED")
            return 0

    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(main())
