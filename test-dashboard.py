#!/usr/bin/env python3
"""
PodForger Test Dashboard - Interactive test results visualization
Generates a beautiful HTML dashboard from pytest JSON output
"""

import json
import sys
from pathlib import Path
from datetime import datetime
import html


def escape_html(text):
    """Escape HTML special characters"""
    return html.escape(text) if text else ""


def get_error_details(test):
    """Extract error details from test result"""
    error_text = None
    error_stage = None

    # Check each stage for failures
    for stage in ['setup', 'call', 'teardown']:
        stage_data = test.get(stage, {})
        if stage_data.get('outcome') == 'failed':
            error_text = stage_data.get('longrepr', '')
            error_stage = stage
            break

    # If no failure but outcome is error, try to get any available error info
    if not error_text and test.get('outcome') in ['failed', 'error']:
        for stage in ['setup', 'call', 'teardown']:
            stage_data = test.get(stage, {})
            if stage_data.get('longrepr'):
                error_text = stage_data.get('longrepr', '')
                error_stage = stage
                break

    return error_text, error_stage


def generate_test_command(nodeid):
    """Generate pytest command to run specific test"""
    return f"pytest {nodeid} -v"


def generate_dashboard(json_path: str = "tests/output/reports/test-results.json"):
    """Generate HTML dashboard from pytest JSON results"""

    if not Path(json_path).exists():
        print(f"❌ Test results not found: {json_path}")
        print("💡 Run tests with: ./test-runner.sh unit")
        return

    with open(json_path) as f:
        results = json.load(f)

    # Extract metrics
    total = results['summary']['total']
    passed = results['summary'].get('passed', 0)
    failed = results['summary'].get('failed', 0)
    skipped = results['summary'].get('skipped', 0)
    errors = results['summary'].get('error', 0)
    duration = results['duration']

    pass_rate = (passed / total * 100) if total > 0 else 0

    # Load coverage if available
    coverage_data = None
    coverage_path = "tests/output/coverage/coverage.json"
    if Path(coverage_path).exists():
        with open(coverage_path) as f:
            coverage_data = json.load(f)

    # Generate HTML with embedded JavaScript
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PodForger Test Dashboard</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Inter', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
            line-height: 1.6;
        }}

        .container {{
            max-width: 1600px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}

        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding-bottom: 30px;
            border-bottom: 3px solid #f0f0f0;
        }}

        h1 {{
            font-size: 3em;
            color: #2d3748;
            margin-bottom: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}

        .subtitle {{
            color: #718096;
            font-size: 1.2em;
        }}

        .timestamp {{
            font-size: 0.9em;
            color: #a0aec0;
            margin-top: 10px;
        }}

        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}

        .metric {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px 20px;
            border-radius: 15px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
            transition: transform 0.2s;
        }}

        .metric:hover {{
            transform: translateY(-5px);
        }}

        .metric.success {{
            background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
        }}

        .metric.danger {{
            background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
        }}

        .metric.warning {{
            background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);
        }}

        .metric-value {{
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
        }}

        .metric-label {{
            font-size: 1em;
            opacity: 0.9;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}

        .progress-bar {{
            width: 100%;
            height: 30px;
            background: #f0f0f0;
            border-radius: 15px;
            overflow: hidden;
            margin: 30px 0;
            box-shadow: inset 0 2px 5px rgba(0,0,0,0.1);
        }}

        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #48bb78 0%, #38a169 100%);
            transition: width 1s ease-out;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
            font-size: 14px;
        }}

        .test-results {{
            margin-top: 30px;
        }}

        .test-category {{
            margin-bottom: 30px;
            background: #f7fafc;
            padding: 25px;
            border-radius: 12px;
        }}

        .test-category h3 {{
            color: #2d3748;
            margin-bottom: 20px;
            font-size: 1.4em;
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .test-item {{
            margin: 10px 0;
            border-radius: 10px;
            background: white;
            border: 2px solid #e2e8f0;
            overflow: hidden;
            transition: all 0.2s;
        }}

        .test-item:hover {{
            border-color: #cbd5e0;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        }}

        .test-item.failed {{
            border-color: #feb2b2;
        }}

        .test-item.error {{
            border-color: #fc8181;
        }}

        .test-item.skipped {{
            border-color: #fbd38d;
        }}

        .test-header {{
            padding: 15px 20px;
            display: flex;
            align-items: center;
            gap: 12px;
            cursor: pointer;
            user-select: none;
        }}

        .test-header:hover {{
            background: #f7fafc;
        }}

        .status-icon {{
            font-size: 1.5em;
            flex-shrink: 0;
        }}

        .test-name {{
            flex: 1;
            color: #2d3748;
            font-weight: 500;
            font-size: 0.95em;
        }}

        .test-duration {{
            color: #718096;
            font-size: 0.85em;
            padding: 4px 10px;
            background: #edf2f7;
            border-radius: 12px;
            flex-shrink: 0;
        }}

        .expand-icon {{
            color: #a0aec0;
            font-size: 1.2em;
            transition: transform 0.2s;
            flex-shrink: 0;
        }}

        .test-item.expanded .expand-icon {{
            transform: rotate(90deg);
        }}

        .test-details {{
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease-out;
            border-top: 1px solid #e2e8f0;
        }}

        .test-item.expanded .test-details {{
            max-height: 2000px;
            transition: max-height 0.5s ease-in;
        }}

        .test-details-content {{
            padding: 20px;
        }}

        .detail-section {{
            margin-bottom: 20px;
        }}

        .detail-section:last-child {{
            margin-bottom: 0;
        }}

        .detail-label {{
            font-weight: 600;
            color: #4a5568;
            font-size: 0.9em;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 6px;
        }}

        .command-box {{
            background: #2d3748;
            color: #e2e8f0;
            padding: 12px 16px;
            border-radius: 8px;
            font-family: 'Monaco', 'Menlo', 'Courier New', monospace;
            font-size: 0.85em;
            position: relative;
            overflow-x: auto;
        }}

        .command-box code {{
            color: #68d391;
        }}

        .error-box {{
            background: #fff5f5;
            border: 1px solid #feb2b2;
            border-left: 4px solid #f56565;
            padding: 16px;
            border-radius: 8px;
            font-family: 'Monaco', 'Menlo', 'Courier New', monospace;
            font-size: 0.8em;
            line-height: 1.5;
            overflow-x: auto;
            white-space: pre-wrap;
            color: #742a2a;
        }}

        .error-stage {{
            display: inline-block;
            background: #f56565;
            color: white;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75em;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .coverage-section {{
            margin: 30px 0;
            padding: 25px;
            background: #f7fafc;
            border-radius: 12px;
        }}

        .coverage-section h3 {{
            color: #2d3748;
            margin-bottom: 20px;
            font-size: 1.4em;
        }}

        .footer {{
            text-align: center;
            margin-top: 40px;
            padding-top: 30px;
            border-top: 2px solid #f0f0f0;
            color: #718096;
        }}

        .footer a {{
            color: #667eea;
            text-decoration: none;
            transition: color 0.2s;
        }}

        .footer a:hover {{
            color: #764ba2;
        }}

        @media (max-width: 768px) {{
            .container {{
                padding: 20px;
            }}

            h1 {{
                font-size: 2em;
            }}

            .metrics {{
                grid-template-columns: repeat(2, 1fr);
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎙️ PodForger Test Dashboard</h1>
            <p class="subtitle">Interactive Test Results & Coverage</p>
            <p class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>

        <div class="metrics">
            <div class="metric success">
                <div class="metric-value">{passed}</div>
                <div class="metric-label">Passed</div>
            </div>
            <div class="metric {'danger' if failed > 0 else 'success'}">
                <div class="metric-value">{failed}</div>
                <div class="metric-label">Failed</div>
            </div>
            <div class="metric {'danger' if errors > 0 else 'warning'}">
                <div class="metric-value">{errors}</div>
                <div class="metric-label">Errors</div>
            </div>
            <div class="metric warning">
                <div class="metric-value">{skipped}</div>
                <div class="metric-label">Skipped</div>
            </div>
            <div class="metric">
                <div class="metric-value">{total}</div>
                <div class="metric-label">Total</div>
            </div>
            <div class="metric">
                <div class="metric-value">{duration:.1f}s</div>
                <div class="metric-label">Duration</div>
            </div>
        </div>

        <div class="progress-bar">
            <div class="progress-fill" style="width: {pass_rate}%">
                {pass_rate:.1f}% Pass Rate
            </div>
        </div>
"""

    # Add coverage section if available
    if coverage_data:
        coverage_pct = coverage_data['totals']['percent_covered']
        html_content += f"""
        <div class="coverage-section">
            <h3>📊 Code Coverage</h3>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {coverage_pct}%; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);">
                    {coverage_pct:.2f}% Coverage
                </div>
            </div>
            <p style="margin-top: 15px; color: #718096;">
                {'✅ Meets 80% requirement' if coverage_pct >= 80 else '⚠️ Below 80% requirement'}
            </p>
        </div>
"""

    # Organize tests by status
    tests_by_status = {
        'passed': [],
        'failed': [],
        'error': [],
        'skipped': []
    }

    for test in results.get('tests', []):
        outcome = test.get('outcome', 'passed')
        if outcome in tests_by_status:
            tests_by_status[outcome].append(test)

    html_content += """
        <div class="test-results">
"""

    # Failed tests (highest priority)
    if tests_by_status['failed']:
        html_content += f"""
            <div class="test-category">
                <h3><span>❌</span> Failed Tests ({len(tests_by_status['failed'])})</h3>
"""
        for idx, test in enumerate(tests_by_status['failed']):
            nodeid = test['nodeid']
            name = nodeid.split('::')[-1]
            duration = test.get('call', {}).get('duration', 0) or test.get('setup', {}).get('duration', 0) or 0
            error_text, error_stage = get_error_details(test)
            command = generate_test_command(nodeid)

            html_content += f"""
                <div class="test-item failed" id="failed-{idx}">
                    <div class="test-header" onclick="toggleTest('failed-{idx}')">
                        <span class="status-icon">❌</span>
                        <span class="test-name">{escape_html(name)}</span>
                        <span class="test-duration">{duration:.3f}s</span>
                        <span class="expand-icon">▶</span>
                    </div>
                    <div class="test-details">
                        <div class="test-details-content">
                            <div class="detail-section">
                                <div class="detail-label">📝 Test Path</div>
                                <div style="color: #4a5568; font-size: 0.85em; font-family: monospace; background: #edf2f7; padding: 8px 12px; border-radius: 6px;">
                                    {escape_html(nodeid)}
                                </div>
                            </div>

                            <div class="detail-section">
                                <div class="detail-label">⚡ Run This Test</div>
                                <div class="command-box">
                                    <code>{escape_html(command)}</code>
                                </div>
                            </div>
"""
            if error_text:
                html_content += f"""
                            <div class="detail-section">
                                <div class="detail-label">
                                    🐛 Error Details
                                    {f'<span class="error-stage">{error_stage}</span>' if error_stage else ''}
                                </div>
                                <div class="error-box">{escape_html(error_text)}</div>
                            </div>
"""
            html_content += """
                        </div>
                    </div>
                </div>
"""
        html_content += """
            </div>
"""

    # Error tests
    if tests_by_status['error']:
        html_content += f"""
            <div class="test-category">
                <h3><span>💥</span> Error Tests ({len(tests_by_status['error'])})</h3>
"""
        for idx, test in enumerate(tests_by_status['error']):
            nodeid = test['nodeid']
            name = nodeid.split('::')[-1]
            duration = test.get('setup', {}).get('duration', 0) or 0
            error_text, error_stage = get_error_details(test)
            command = generate_test_command(nodeid)

            html_content += f"""
                <div class="test-item error" id="error-{idx}">
                    <div class="test-header" onclick="toggleTest('error-{idx}')">
                        <span class="status-icon">💥</span>
                        <span class="test-name">{escape_html(name)}</span>
                        <span class="test-duration">{duration:.3f}s</span>
                        <span class="expand-icon">▶</span>
                    </div>
                    <div class="test-details">
                        <div class="test-details-content">
                            <div class="detail-section">
                                <div class="detail-label">📝 Test Path</div>
                                <div style="color: #4a5568; font-size: 0.85em; font-family: monospace; background: #edf2f7; padding: 8px 12px; border-radius: 6px;">
                                    {escape_html(nodeid)}
                                </div>
                            </div>

                            <div class="detail-section">
                                <div class="detail-label">⚡ Run This Test</div>
                                <div class="command-box">
                                    <code>{escape_html(command)}</code>
                                </div>
                            </div>
"""
            if error_text:
                html_content += f"""
                            <div class="detail-section">
                                <div class="detail-label">
                                    🐛 Error Details
                                    {f'<span class="error-stage">{error_stage}</span>' if error_stage else ''}
                                </div>
                                <div class="error-box">{escape_html(error_text)}</div>
                            </div>
"""
            html_content += """
                        </div>
                    </div>
                </div>
"""
        html_content += """
            </div>
"""

    # Skipped tests (show only first 10)
    if tests_by_status['skipped']:
        display_count = min(10, len(tests_by_status['skipped']))
        html_content += f"""
            <div class="test-category">
                <h3><span>⏭️</span> Skipped Tests (showing {display_count} of {len(tests_by_status['skipped'])})</h3>
"""
        for idx, test in enumerate(tests_by_status['skipped'][:10]):
            nodeid = test['nodeid']
            name = nodeid.split('::')[-1]
            command = generate_test_command(nodeid)

            html_content += f"""
                <div class="test-item skipped" id="skipped-{idx}">
                    <div class="test-header" onclick="toggleTest('skipped-{idx}')">
                        <span class="status-icon">⏭️</span>
                        <span class="test-name">{escape_html(name)}</span>
                        <span class="expand-icon">▶</span>
                    </div>
                    <div class="test-details">
                        <div class="test-details-content">
                            <div class="detail-section">
                                <div class="detail-label">📝 Test Path</div>
                                <div style="color: #4a5568; font-size: 0.85em; font-family: monospace; background: #edf2f7; padding: 8px 12px; border-radius: 6px;">
                                    {escape_html(nodeid)}
                                </div>
                            </div>

                            <div class="detail-section">
                                <div class="detail-label">⚡ Run This Test</div>
                                <div class="command-box">
                                    <code>{escape_html(command)}</code>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
"""
        html_content += """
            </div>
"""

    html_content += """
        </div>

        <div class="footer">
            <p>🚀 PodForger - AI-Powered Podcast Generation Platform</p>
            <p style="margin-top: 10px;">
                <a href="../coverage/htmlcov/index.html">📊 View Detailed Coverage Report</a>
            </p>
        </div>
    </div>

    <script>
        function toggleTest(testId) {
            const testItem = document.getElementById(testId);
            testItem.classList.toggle('expanded');
        }

        // Auto-expand first failed/error test on load
        window.addEventListener('DOMContentLoaded', () => {
            const firstFailed = document.querySelector('.test-item.failed, .test-item.error');
            if (firstFailed) {
                firstFailed.classList.add('expanded');
            }
        });
    </script>
</body>
</html>
"""

    # Write dashboard
    output_path = "tests/output/dashboards/test-dashboard.html"
    with open(output_path, 'w') as f:
        f.write(html_content)

    print(f"✅ Dashboard generated: {output_path}")
    print(f"🌐 Open in browser: file://{Path(output_path).absolute()}")


if __name__ == "__main__":
    json_path = sys.argv[1] if len(sys.argv) > 1 else "tests/output/reports/test-results.json"
    generate_dashboard(json_path)
