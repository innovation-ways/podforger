"""
Universal pytest hook for timestamped reports across ALL test types.
Automatically generates JSON results + HTML dashboard after each run.
"""

import pytest
from datetime import datetime
from pathlib import Path
import json
import time


def pytest_configure(config):
    """Generate timestamped report filenames based on test scope"""

    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Determine test scope from command line args
    test_args = " ".join(config.args)

    # Detect test type and scope
    if "tests/unit" in test_args:
        test_type = "unit"
        if "services" in test_args:
            scope = "unit-services"
        elif "api" in test_args:
            scope = "unit-api"
        elif "models" in test_args:
            scope = "unit-models"
        else:
            scope = "unit"
    elif "tests/integration" in test_args:
        test_type = "integration"
        if "integration/api" in test_args:
            scope = "integration-api"
        elif "integration/services" in test_args:
            scope = "integration-services"
        elif "integration/workers" in test_args:
            scope = "integration-workers"
        elif "integration/tasks" in test_args:
            scope = "integration-tasks"
        elif "integration/auth" in test_args:
            scope = "integration-auth"
        elif "integration/models" in test_args:
            scope = "integration-models"
        elif "integration/core" in test_args:
            scope = "integration-core"
        elif "integration/middleware" in test_args:
            scope = "integration-middleware"
        elif "integration/security" in test_args:
            scope = "integration-security"
        else:
            scope = "integration"
    elif "tests/e2e" in test_args or "e2e" in test_args:
        test_type = "e2e"
        scope = "e2e"
    else:
        test_type = "all"
        scope = "all"

    # Set up report directories
    report_dir = Path("/mnt/c/dev/podforger/tests/output/reports")
    coverage_dir = Path("/mnt/c/dev/podforger/tests/output/coverage")
    dashboard_dir = Path("/mnt/c/dev/podforger/tests/output/dashboards")

    for directory in [report_dir, coverage_dir, dashboard_dir]:
        directory.mkdir(parents=True, exist_ok=True)

    # Set timestamped report paths
    json_file = report_dir / f"test-results-{scope}-{timestamp}.json"
    html_file = dashboard_dir / f"test-dashboard-{scope}-{timestamp}.html"
    coverage_html = coverage_dir / f"coverage-{scope}-{timestamp}"

    # Store in config for later use
    config._report_paths = {
        "json": json_file,
        "html": html_file,
        "coverage_html": coverage_html,
        "scope": scope,
        "timestamp": timestamp,
        "test_type": test_type,
    }

    # Override pytest options
    config.option.json_report_file = str(json_file)

    # Add timestamped coverage report paths
    # Note: config.option.cov_report can be either dict or list depending on how pytest was called
    if hasattr(config.option, "cov_report") and config.option.cov_report is not None:
        if isinstance(config.option.cov_report, dict):
            # It's a dict, update it
            config.option.cov_report["html"] = str(coverage_html)
            xml_file = coverage_dir / f"coverage-{scope}-{timestamp}.xml"
            config.option.cov_report["xml"] = str(xml_file)
            json_cov = coverage_dir / f"coverage-{scope}-{timestamp}.json"
            config.option.cov_report["json"] = str(json_cov)
        elif isinstance(config.option.cov_report, list):
            # It's a list, append to it
            config.option.cov_report.append(f"html:{coverage_html}")
            xml_file = coverage_dir / f"coverage-{scope}-{timestamp}.xml"
            config.option.cov_report.append(f"xml:{xml_file}")
            json_cov = coverage_dir / f"coverage-{scope}-{timestamp}.json"
            config.option.cov_report.append(f"json:{json_cov}")

    # Create/update symlinks to latest reports
    _create_latest_symlinks(
        report_dir,
        dashboard_dir,
        coverage_dir,
        scope,
        {"json": json_file.name, "html": html_file.name, "coverage": coverage_html.name},
    )

    print(f"\n{'=' * 60}")
    print(f"📊 Test Scope: {scope}")
    print(f"📁 Reports will be saved to:")
    print(f"   JSON:      {json_file.name}")
    print(f"   Dashboard: {html_file.name}")
    print(f"   Coverage:  {coverage_html.name}/")
    print(f"{'=' * 60}\n")


def _create_latest_symlinks(report_dir, dashboard_dir, coverage_dir, scope, filenames):
    """Create symlinks to latest reports for each scope"""

    # JSON report symlink
    latest_json = report_dir / f"test-results-{scope}-latest.json"
    if latest_json.exists() or latest_json.is_symlink():
        latest_json.unlink()
    latest_json.symlink_to(filenames["json"])

    # HTML dashboard symlink
    latest_html = dashboard_dir / f"test-dashboard-{scope}-latest.html"
    if latest_html.exists() or latest_html.is_symlink():
        latest_html.unlink()
    latest_html.symlink_to(filenames["html"])

    # Coverage HTML symlink
    latest_cov = coverage_dir / f"coverage-{scope}-latest"
    if latest_cov.exists() or latest_cov.is_symlink():
        latest_cov.unlink()
    latest_cov.symlink_to(filenames["coverage"])


def pytest_sessionfinish(session, exitstatus):
    """
    Auto-generate HTML dashboard after test run completes.
    This hook runs AFTER all tests finish.
    """
    config = session.config

    if not hasattr(config, "_report_paths"):
        return  # No report paths configured

    paths = config._report_paths
    json_file = paths["json"]
    html_file = paths["html"]
    scope = paths["scope"]

    # Wait a moment for JSON report to be written
    time.sleep(0.5)

    # Check if JSON report exists
    if not json_file.exists():
        print(f"\n⚠️  JSON report not found: {json_file}")
        return

    print(f"\n{'=' * 60}")
    print(f"📊 Generating HTML Dashboard...")
    print(f"{'=' * 60}\n")

    # Generate HTML dashboard from JSON report
    try:
        _generate_html_dashboard(json_file, html_file, scope)
        print(f"✅ Dashboard generated: {html_file.name}")
        print(f"   Open with: file://{html_file}")
    except Exception as e:
        print(f"❌ Failed to generate dashboard: {e}")
        import traceback

        traceback.print_exc()

    print(f"\n{'=' * 60}")
    print(f"📁 All reports saved:")
    print(f"   JSON:      {json_file}")
    print(f"   Dashboard: {html_file}")
    if paths["coverage_html"].exists():
        print(f"   Coverage:  {paths['coverage_html']}/index.html")
    print(f"{'=' * 60}\n")


def _generate_html_dashboard(json_file: Path, html_file: Path, scope: str):
    """Generate HTML dashboard from JSON test results"""

    # Load JSON results
    with open(json_file) as f:
        data = json.load(f)

    # Extract summary stats
    summary = data.get("summary", {})
    total = summary.get("total", 0)
    passed = summary.get("passed", 0)
    failed = summary.get("failed", 0)
    skipped = summary.get("skipped", 0)
    duration = data.get("duration", 0)

    # Calculate pass rate
    pass_rate = (passed / total * 100) if total > 0 else 0

    # Generate HTML
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Test Dashboard - {scope}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{ background: white; padding: 30px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header .scope {{ color: #666; font-size: 14px; text-transform: uppercase; letter-spacing: 1px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 20px; }}
        .stat-card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .stat-card .label {{ color: #666; font-size: 12px; text-transform: uppercase; margin-bottom: 5px; }}
        .stat-card .value {{ font-size: 32px; font-weight: bold; }}
        .stat-card.passed .value {{ color: #22c55e; }}
        .stat-card.failed .value {{ color: #ef4444; }}
        .stat-card.skipped .value {{ color: #f59e0b; }}
        .stat-card.duration .value {{ color: #3b82f6; }}
        .progress-bar {{ width: 100%; height: 30px; background: #e5e7eb; border-radius: 15px; overflow: hidden; margin: 20px 0; }}
        .progress-fill {{ height: 100%; background: linear-gradient(90deg, #22c55e, #10b981); transition: width 0.3s; }}
        .progress-text {{ text-align: center; margin-top: 10px; font-size: 14px; color: #666; }}
        .failures {{ background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .failure-item {{ border-left: 4px solid #ef4444; padding: 15px; margin: 15px 0; background: #fef2f2; border-radius: 4px; }}
        .failure-item .test-name {{ font-weight: bold; margin-bottom: 10px; color: #991b1b; font-size: 14px; }}
        .test-command {{ background: #f9fafb; padding: 10px; border-radius: 4px; margin: 10px 0; display: flex; align-items: center; gap: 10px; }}
        .command-label {{ font-size: 12px; color: #666; font-weight: 600; }}
        .command-text {{ flex: 1; font-family: monospace; font-size: 12px; color: #1f2937; background: white; padding: 6px 10px; border-radius: 3px; border: 1px solid #e5e7eb; }}
        .copy-btn {{ background: #3b82f6; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; white-space: nowrap; transition: background 0.2s; }}
        .copy-btn:hover {{ background: #2563eb; }}
        .copy-btn:active {{ background: #1d4ed8; }}
        .copy-btn.copied {{ background: #22c55e; }}
        .error-container {{ margin-top: 10px; }}
        .error {{ font-family: monospace; font-size: 11px; color: #666; white-space: pre-wrap; word-wrap: break-word; line-height: 1.5; background: #fff; padding: 10px; border-radius: 4px; border: 1px solid #e5e7eb; }}
        .error-preview {{ max-height: 150px; overflow: hidden; position: relative; }}
        .error-full {{ max-height: none; }}
        .expand-btn {{ margin-top: 10px; background: #6b7280; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-size: 12px; transition: background 0.2s; }}
        .expand-btn:hover {{ background: #4b5563; }}
        .expand-btn.expanded {{ background: #374151; }}
        .footer {{ text-align: center; margin-top: 30px; color: #666; font-size: 12px; }}
    </style>
    <script>
        function copyCommand(cmdId, btnElement) {{
            const cmdElement = document.getElementById(cmdId);
            const text = cmdElement.textContent;

            navigator.clipboard.writeText(text).then(function() {{
                // Show success feedback
                const originalText = btnElement.textContent;
                btnElement.textContent = '✓ Copied!';
                btnElement.classList.add('copied');

                // Reset after 2 seconds
                setTimeout(function() {{
                    btnElement.textContent = originalText;
                    btnElement.classList.remove('copied');
                }}, 2000);
            }}).catch(function(err) {{
                alert('Failed to copy: ' + err);
            }});
        }}

        function toggleError(idx) {{
            const preview = document.getElementById('preview-' + idx);
            const full = document.getElementById('full-' + idx);
            const btn = document.getElementById('btn-' + idx);

            if (full.style.display === 'none') {{
                // Show full error
                preview.style.display = 'none';
                full.style.display = 'block';
                btn.textContent = '▲ Hide full error';
                btn.classList.add('expanded');
            }} else {{
                // Show preview
                preview.style.display = 'block';
                full.style.display = 'none';
                btn.textContent = '▼ Show full error';
                btn.classList.remove('expanded');
            }}
        }}
    </script>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="scope">{scope}</div>
            <h1>Test Results Dashboard</h1>
        </div>

        <div class="stats">
            <div class="stat-card">
                <div class="label">Total Tests</div>
                <div class="value">{total}</div>
            </div>
            <div class="stat-card passed">
                <div class="label">Passed</div>
                <div class="value">{passed}</div>
            </div>
            <div class="stat-card failed">
                <div class="label">Failed</div>
                <div class="value">{failed}</div>
            </div>
            <div class="stat-card skipped">
                <div class="label">Skipped</div>
                <div class="value">{skipped}</div>
            </div>
            <div class="stat-card duration">
                <div class="label">Duration</div>
                <div class="value">{duration:.1f}s</div>
            </div>
        </div>

        <div class="progress-bar">
            <div class="progress-fill" style="width: {pass_rate}%"></div>
        </div>
        <div class="progress-text">Pass Rate: {pass_rate:.1f}%</div>

        {_generate_failures_html(data)}

        <div class="footer">
            Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | PodForger Test Suite
        </div>
    </div>
</body>
</html>"""

    # Write HTML file
    with open(html_file, "w") as f:
        f.write(html_content)


def _generate_failures_html(data: dict) -> str:
    """Generate HTML for test failures with expandable errors and copy commands"""
    tests = data.get("tests", [])
    failures = [t for t in tests if t.get("outcome") == "failed"]

    if not failures:
        return '<div class="failures"><h2 style="color: #22c55e;">✅ All tests passed!</h2></div>'

    html = '<div class="failures"><h2 style="margin-bottom: 20px;">❌ Failed Tests</h2>'

    for idx, failure in enumerate(failures):
        nodeid = failure.get("nodeid", "Unknown")
        error_msg = failure.get("call", {}).get("longrepr", "No error message")

        # Convert error to string if it's not already
        if not isinstance(error_msg, str):
            error_msg = str(error_msg)

        # Generate pytest command to run this specific test
        # Remove "backend/" prefix if present for cleaner command
        test_path = nodeid.replace("backend/", "")
        pytest_command = f"cd backend && pytest {test_path} -v"

        # Create preview (first 300 chars) and full error
        error_preview = error_msg[:300] if len(error_msg) > 300 else error_msg
        show_expand = len(error_msg) > 300

        html += f"""
        <div class="failure-item" id="failure-{idx}">
            <div class="test-name">{nodeid}</div>

            <div class="test-command">
                <span class="command-label">Run this test:</span>
                <code class="command-text" id="cmd-{idx}">{pytest_command}</code>
                <button class="copy-btn" onclick="copyCommand('cmd-{
            idx
        }', this)" title="Copy command">
                    📋 Copy
                </button>
            </div>

            <div class="error-container">
                <div class="error error-preview" id="preview-{idx}">{error_preview}</div>
                {
            ""
            if not show_expand
            else f'''
                <div class="error error-full" id="full-{idx}" style="display: none;">{error_msg}</div>
                <button class="expand-btn" onclick="toggleError({idx})" id="btn-{idx}">
                    ▼ Show full error
                </button>
                '''
        }
            </div>
        </div>
        """

    if len(failures) > 50:
        html += f'<p style="margin-top: 20px; color: #666;">Showing first 50 of {len(failures)} failures</p>'

    html += "</div>"
    return html
