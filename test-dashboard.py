#!/usr/bin/env python3
"""
PodForger Test Dashboard - Real-time test results visualization
Generates a beautiful HTML dashboard from pytest JSON output
"""

import json
import sys
from pathlib import Path
from datetime import datetime

def generate_dashboard(json_path: str = "backend/test-results.json"):
    """Generate HTML dashboard from pytest JSON results"""

    if not Path(json_path).exists():
        print(f"❌ Test results not found: {json_path}")
        print("💡 Run tests with: ./test-runner.sh coverage")
        return

    with open(json_path) as f:
        results = json.load(f)

    # Extract metrics
    total = results['summary']['total']
    passed = results['summary'].get('passed', 0)
    failed = results['summary'].get('failed', 0)
    skipped = results['summary'].get('skipped', 0)
    duration = results['duration']

    pass_rate = (passed / total * 100) if total > 0 else 0

    # Load coverage if available
    coverage_data = None
    coverage_path = "backend/coverage.json"
    if Path(coverage_path).exists():
        with open(coverage_path) as f:
            coverage_data = json.load(f)

    # Generate HTML
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PodForger Test Dashboard</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1400px;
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
        }}
        .subtitle {{
            color: #718096;
            font-size: 1.2em;
        }}
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        .metric {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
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
            font-size: 3em;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        .metric-label {{
            font-size: 1.1em;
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
            padding: 20px;
            border-radius: 10px;
        }}
        .test-category h3 {{
            color: #2d3748;
            margin-bottom: 15px;
            font-size: 1.5em;
        }}
        .test-item {{
            padding: 12px 15px;
            margin: 8px 0;
            border-radius: 8px;
            display: flex;
            align-items: center;
            gap: 10px;
            background: white;
            border-left: 4px solid #48bb78;
        }}
        .test-item.failed {{
            border-left-color: #f56565;
            background: #fff5f5;
        }}
        .test-item.skipped {{
            border-left-color: #ed8936;
            background: #fffaf0;
        }}
        .status-icon {{
            font-size: 1.5em;
        }}
        .test-name {{
            flex: 1;
            color: #2d3748;
        }}
        .test-duration {{
            color: #718096;
            font-size: 0.9em;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            padding-top: 30px;
            border-top: 2px solid #f0f0f0;
            color: #718096;
        }}
        .timestamp {{
            font-size: 0.9em;
            color: #a0aec0;
        }}
        .coverage-section {{
            margin: 30px 0;
            padding: 25px;
            background: #f7fafc;
            border-radius: 10px;
        }}
        .coverage-section h3 {{
            color: #2d3748;
            margin-bottom: 20px;
            font-size: 1.5em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎙️ PodForger Test Dashboard</h1>
            <p class="subtitle">Comprehensive Test Results & Coverage</p>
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
        html += f"""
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

    # Add test results by category
    tests_by_status = {
        'passed': [],
        'failed': [],
        'skipped': []
    }

    for test in results.get('tests', []):
        outcome = test.get('outcome', 'passed')
        if outcome in tests_by_status:
            tests_by_status[outcome].append(test)

    html += """
        <div class="test-results">
"""

    # Failed tests (show first)
    if tests_by_status['failed']:
        html += """
            <div class="test-category">
                <h3>❌ Failed Tests</h3>
"""
        for test in tests_by_status['failed']:
            name = test['nodeid'].split('::')[-1]
            duration = test.get('duration', 0)
            html += f"""
                <div class="test-item failed">
                    <span class="status-icon">❌</span>
                    <span class="test-name">{name}</span>
                    <span class="test-duration">{duration:.3f}s</span>
                </div>
"""
        html += """
            </div>
"""

    # Skipped tests
    if tests_by_status['skipped']:
        html += """
            <div class="test-category">
                <h3>⏭️ Skipped Tests</h3>
"""
        for test in tests_by_status['skipped'][:10]:  # Show first 10
            name = test['nodeid'].split('::')[-1]
            html += f"""
                <div class="test-item skipped">
                    <span class="status-icon">⏭️</span>
                    <span class="test-name">{name}</span>
                </div>
"""
        if len(tests_by_status['skipped']) > 10:
            html += f"""
                <p style="text-align: center; color: #718096; margin-top: 10px;">
                    ... and {len(tests_by_status['skipped']) - 10} more skipped tests
                </p>
"""
        html += """
            </div>
"""

    html += """
        </div>

        <div class="footer">
            <p>🚀 PodForger - AI-Powered Podcast Generation Platform</p>
            <p style="margin-top: 10px;">
                <a href="htmlcov/index.html" style="color: #667eea; text-decoration: none;">
                    📊 View Detailed Coverage Report
                </a>
            </p>
        </div>
    </div>
</body>
</html>
"""

    # Write dashboard
    output_path = "backend/test-dashboard.html"
    with open(output_path, 'w') as f:
        f.write(html)

    print(f"✅ Dashboard generated: {output_path}")
    print(f"🌐 Open in browser: file://{Path(output_path).absolute()}")

if __name__ == "__main__":
    json_path = sys.argv[1] if len(sys.argv) > 1 else "backend/test-results.json"
    generate_dashboard(json_path)
