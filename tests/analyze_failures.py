#!/usr/bin/env python3
"""
Integration Test Failure Analysis Script

Analyzes test failure patterns from pytest JSON output and categorizes them
for systematic fixing using the 3-stage approach.

Usage:
    python analyze_failures.py tests/output/reports/test-results-integration-*.json
"""

import json
import sys
import re
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Any
import csv


class FailureAnalyzer:
    """Analyzes test failures and categorizes them for systematic fixing."""

    # Error pattern categories
    ERROR_PATTERNS = {
        'fixture': [
            r'fixture .* not found',
            r'ScopeMismatch',
            r'setup failed',
            r'teardown failed',
            r'@pytest.fixture',
        ],
        'import': [
            r'ModuleNotFoundError',
            r'ImportError',
            r'cannot import name',
            r'No module named',
        ],
        'assertion': [
            r'AssertionError: assert',
            r'AssertionError',
            r'assert .* in',
            r'assert .* ==',
        ],
        'database': [
            r'IntegrityError',
            r'DataError',
            r'OperationalError',
            r'relation .* does not exist',
            r'column .* does not exist',
        ],
        'api_contract': [
            r'KeyError',
            r'key .* not found',
            r'assert .* in \{',
            r'expected .* got .*',
        ],
        'http_error': [
            r'status_code.*!= 200',
            r'status_code.*!= 201',
            r'401 Unauthorized',
            r'403 Forbidden',
            r'404 Not Found',
            r'500 Internal',
        ],
        'timeout': [
            r'TimeoutError',
            r'asyncio.TimeoutError',
            r'Connection timeout',
        ],
    }

    def __init__(self, json_path: Path):
        """Initialize analyzer with test results JSON."""
        self.json_path = json_path
        with open(json_path) as f:
            self.data = json.load(f)

        self.tests = self.data.get('tests', [])
        self.failures = [t for t in self.tests if t.get('outcome') == 'failed']

        print(f"📊 Loaded {len(self.tests)} tests, {len(self.failures)} failures")

    def categorize_by_error_type(self) -> Dict[str, List[Dict]]:
        """Categorize failures by error pattern."""
        categories = defaultdict(list)

        for test in self.failures:
            error_msg = self._extract_error_message(test)
            category = self._classify_error(error_msg)

            categories[category].append({
                'test_id': test.get('nodeid', ''),
                'error': error_msg,
                'file': self._extract_file(test),
                'test_name': self._extract_test_name(test),
            })

        return dict(categories)

    def categorize_by_file(self) -> Dict[str, List[Dict]]:
        """Categorize failures by test file."""
        by_file = defaultdict(list)

        for test in self.failures:
            file_path = self._extract_file(test)
            error_msg = self._extract_error_message(test)

            by_file[file_path].append({
                'test_id': test.get('nodeid', ''),
                'test_name': self._extract_test_name(test),
                'error': error_msg,
                'error_type': self._classify_error(error_msg),
            })

        return dict(by_file)

    def identify_root_causes(self) -> Dict[str, Any]:
        """Identify potential root causes affecting multiple tests."""
        root_causes = {
            'fixture_issues': [],
            'import_issues': [],
            'schema_issues': [],
            'shared_code_issues': [],
        }

        # Fixture issues
        by_error = self.categorize_by_error_type()
        if 'fixture' in by_error and len(by_error['fixture']) > 5:
            root_causes['fixture_issues'].append({
                'type': 'Multiple fixture failures',
                'count': len(by_error['fixture']),
                'files': list(set(t['file'] for t in by_error['fixture'])),
                'priority': 'CRITICAL',
            })

        # Import issues
        if 'import' in by_error and len(by_error['import']) > 3:
            root_causes['import_issues'].append({
                'type': 'Import/dependency errors',
                'count': len(by_error['import']),
                'files': list(set(t['file'] for t in by_error['import'])),
                'priority': 'HIGH',
            })

        # Database/schema issues
        if 'database' in by_error and len(by_error['database']) > 10:
            root_causes['schema_issues'].append({
                'type': 'Database schema mismatches',
                'count': len(by_error['database']),
                'files': list(set(t['file'] for t in by_error['database'])),
                'priority': 'HIGH',
            })

        # API contract issues (could be systemic)
        if 'api_contract' in by_error and len(by_error['api_contract']) > 20:
            root_causes['shared_code_issues'].append({
                'type': 'API contract mismatches (snake_case vs camelCase)',
                'count': len(by_error['api_contract']),
                'files': list(set(t['file'] for t in by_error['api_contract'])),
                'priority': 'HIGH',
                'likely_cause': 'Inconsistent serialization in API responses',
            })

        return root_causes

    def generate_work_packages(self) -> List[Dict]:
        """Generate work packages for Stage 3 parallel fixing."""
        by_file = self.categorize_by_file()

        # Sort files by failure count (descending)
        sorted_files = sorted(by_file.items(), key=lambda x: len(x[1]), reverse=True)

        packages = []
        for idx, (file_path, failures) in enumerate(sorted_files, 1):
            packages.append({
                'package_id': idx,
                'file': file_path,
                'failure_count': len(failures),
                'error_types': list(set(f['error_type'] for f in failures)),
                'test_names': [f['test_name'] for f in failures],
                'branch_name': f"fix/integration-{Path(file_path).stem}",
            })

        return packages

    def _extract_error_message(self, test: Dict) -> str:
        """Extract error message from test result."""
        call = test.get('call', {})
        longrepr = call.get('longrepr', '')

        if isinstance(longrepr, str):
            return longrepr
        elif isinstance(longrepr, list):
            return '\n'.join(str(item) for item in longrepr)

        return str(longrepr)

    def _extract_file(self, test: Dict) -> str:
        """Extract file path from test node ID."""
        nodeid = test.get('nodeid', '')
        return nodeid.split('::')[0] if '::' in nodeid else nodeid

    def _extract_test_name(self, test: Dict) -> str:
        """Extract test name from test node ID."""
        nodeid = test.get('nodeid', '')
        parts = nodeid.split('::')
        return parts[-1] if len(parts) > 1 else nodeid

    def _classify_error(self, error_msg: str) -> str:
        """Classify error message into category."""
        for category, patterns in self.ERROR_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, error_msg, re.IGNORECASE):
                    return category
        return 'other'

    def print_summary(self):
        """Print analysis summary to console."""
        print("\n" + "="*80)
        print("🔍 FAILURE ANALYSIS SUMMARY")
        print("="*80)

        # By error type
        print("\n📋 BY ERROR TYPE:")
        by_type = self.categorize_by_error_type()
        for error_type, tests in sorted(by_type.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"  • {error_type:15} : {len(tests):3} failures")

        # By file (top 10)
        print("\n📁 BY FILE (Top 10):")
        by_file = self.categorize_by_file()
        for file_path, tests in sorted(by_file.items(), key=lambda x: len(x[1]), reverse=True)[:10]:
            file_name = Path(file_path).name
            print(f"  • {file_name:40} : {len(tests):3} failures")

        # Root causes
        print("\n🎯 POTENTIAL ROOT CAUSES:")
        root_causes = self.identify_root_causes()
        for category, issues in root_causes.items():
            if issues:
                for issue in issues:
                    print(f"  • [{issue['priority']}] {issue['type']}: {issue['count']} failures")
                    print(f"    Affected files: {len(issue['files'])}")

        print("\n" + "="*80)

    def export_to_csv(self, output_path: Path):
        """Export analysis to CSV for tracking."""
        by_file = self.categorize_by_file()

        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'Package ID', 'File', 'Failure Count', 'Error Types',
                'Branch Name', 'Status', 'Assigned Agent', 'Notes'
            ])

            packages = self.generate_work_packages()
            for pkg in packages:
                writer.writerow([
                    pkg['package_id'],
                    pkg['file'],
                    pkg['failure_count'],
                    ', '.join(pkg['error_types']),
                    pkg['branch_name'],
                    'PENDING',  # Status
                    '',  # Assigned Agent
                    '',  # Notes
                ])

        print(f"✅ Exported work packages to: {output_path}")

    def export_stage2_candidates(self, output_path: Path):
        """Export Stage 2 root cause fix candidates."""
        root_causes = self.identify_root_causes()

        with open(output_path, 'w') as f:
            f.write("# Stage 2: Root Cause Fix Candidates\n\n")
            f.write("These issues affect multiple tests and should be fixed FIRST.\n\n")

            for category, issues in root_causes.items():
                if issues:
                    f.write(f"## {category.replace('_', ' ').title()}\n\n")
                    for issue in issues:
                        f.write(f"### {issue['type']} ({issue['count']} failures)\n")
                        f.write(f"**Priority**: {issue['priority']}\n\n")
                        f.write(f"**Affected files**: {len(issue['files'])}\n")
                        f.write("```\n")
                        for file_path in issue['files'][:10]:  # Limit to 10
                            f.write(f"- {file_path}\n")
                        f.write("```\n\n")

                        if 'likely_cause' in issue:
                            f.write(f"**Likely Cause**: {issue['likely_cause']}\n\n")

                        f.write("---\n\n")

        print(f"✅ Exported root cause candidates to: {output_path}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python analyze_failures.py <test-results.json>")
        sys.exit(1)

    json_path = Path(sys.argv[1])
    if not json_path.exists():
        print(f"❌ File not found: {json_path}")
        sys.exit(1)

    # Run analysis
    analyzer = FailureAnalyzer(json_path)
    analyzer.print_summary()

    # Export results
    output_dir = json_path.parent.parent / 'analysis'
    output_dir.mkdir(exist_ok=True)

    timestamp = json_path.stem.split('-')[-1]

    analyzer.export_to_csv(output_dir / f'work-packages-{timestamp}.csv')
    analyzer.export_stage2_candidates(output_dir / f'root-causes-{timestamp}.md')

    print(f"\n📦 Analysis complete! Check {output_dir}/ for results.")


if __name__ == '__main__':
    main()
