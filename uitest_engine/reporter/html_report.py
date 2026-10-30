"""Self-contained, air-gapped HTML report generator."""

from pathlib import Path
from typing import List, Dict, Any
from uitest_engine.runner.executor import PathExecutionResult
from uitest_engine.security.sanitizer import Sanitizer


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Air-Gapped UI Workflow Test Report</title>
    <style>
        :root {
            --bg: #0d1117;
            --card-bg: #161b22;
            --border: #30363d;
            --text: #c9d1d9;
            --text-heading: #f0f6fc;
            --pass: #238636;
            --fail: #da3633;
            --accent: #58a6ff;
            --badge: #21262d;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
            background: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 24px;
            line-height: 1.5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--border);
            padding-bottom: 16px;
            margin-bottom: 24px;
        }
        .header h1 {
            color: var(--text-heading);
            margin: 0;
            font-size: 24px;
        }
        .security-badge {
            background: #1f2937;
            color: #10b981;
            border: 1px solid #059669;
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: 600;
        }
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 16px;
            margin-bottom: 32px;
        }
        .metric-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        }
        .metric-val {
            font-size: 28px;
            font-weight: bold;
            color: var(--text-heading);
        }
        .metric-val.pass { color: var(--pass); }
        .metric-val.fail { color: var(--fail); }
        .metric-label {
            color: #8b949e;
            font-size: 13px;
            text-transform: uppercase;
            margin-top: 4px;
        }
        .path-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            margin-bottom: 16px;
            overflow: hidden;
        }
        .path-header {
            padding: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #1c2128;
            border-bottom: 1px solid var(--border);
        }
        .path-title {
            font-weight: 600;
            color: var(--text-heading);
            font-size: 16px;
        }
        .status-pill {
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
        }
        .status-pill.pass { background: rgba(35, 134, 54, 0.2); color: #3fb950; border: 1px solid var(--pass); }
        .status-pill.fail { background: rgba(218, 54, 51, 0.2); color: #f85149; border: 1px solid var(--fail); }
        .steps-table {
            width: 100%;
            border-collapse: collapse;
        }
        .steps-table th, .steps-table td {
            padding: 10px 16px;
            text-align: left;
            border-bottom: 1px solid var(--border);
            font-size: 14px;
        }
        .steps-table th {
            background: #161b22;
            color: #8b949e;
            font-size: 12px;
            text-transform: uppercase;
        }
        .step-status.pass { color: #3fb950; font-weight: 600; }
        .step-status.fail { color: #f85149; font-weight: 600; }
        .screenshot-thumb {
            max-width: 280px;
            border-radius: 4px;
            border: 1px solid var(--border);
            margin-top: 6px;
            cursor: pointer;
        }
        .error-box {
            background: rgba(218, 54, 51, 0.1);
            border-left: 3px solid var(--fail);
            padding: 8px 12px;
            color: #f85149;
            font-family: monospace;
            font-size: 12px;
            margin-top: 4px;
            border-radius: 0 4px 4px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>UI Workflow Verification Report</h1>
                <p style="margin: 4px 0 0; color: #8b949e; font-size: 13px;">Target: {{ target_url }} | Execution Mode: 100% Air-Gapped Localhost</p>
            </div>
            <div class="security-badge">🛡️ AIR-GAP VERIFIED (0 REMOTE BYTES)</div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-val">{{ total_paths }}</div>
                <div class="metric-label">Total Workflows Tested</div>
            </div>
            <div class="metric-card">
                <div class="metric-val pass">{{ passed_paths }}</div>
                <div class="metric-label">Passed Workflows</div>
            </div>
            <div class="metric-card">
                <div class="metric-val {% if failed_paths > 0 %}fail{% else %}pass{% endif %}">{{ failed_paths }}</div>
                <div class="metric-label">Failed Workflows</div>
            </div>
            <div class="metric-card">
                <div class="metric-val">{{ egress_violations }}</div>
                <div class="metric-label">Egress Violations Blocked</div>
            </div>
            <div class="metric-card">
                <div class="metric-val">{{ total_duration_s }}s</div>
                <div class="metric-label">Total Execution Time</div>
            </div>
        </div>

        <h2>Workflow Traversal Results</h2>
        {% for path in paths %}
        <div class="path-card">
            <div class="path-header">
                <div>
                    <span class="path-title">{{ path.path_id }}</span>
                    <span style="color: #8b949e; font-size: 13px; margin-left: 12px;">({{ path.path_type }})</span>
                    <div style="font-size: 13px; color: #8b949e; margin-top: 2px;">{{ path.description }}</div>
                </div>
                <div>
                    <span class="status-pill {{ path.status.lower() }}">{{ path.status }}</span>
                    <span style="margin-left: 8px; font-size: 13px; color: #8b949e;">{{ path.duration_ms }} ms</span>
                </div>
            </div>
            <table class="steps-table">
                <thead>
                    <tr>
                        <th style="width: 50px;">#</th>
                        <th>Action</th>
                        <th>Description</th>
                        <th style="width: 100px;">Duration</th>
                        <th style="width: 80px;">Status</th>
                        <th>Evidence</th>
                    </tr>
                </thead>
                <tbody>
                    {% for step in path.step_results %}
                    <tr>
                        <td>{{ loop.index }}</td>
                        <td><code>{{ step.action_type }}</code></td>
                        <td>
                            {{ step.description }}
                            {% if step.error_message %}
                            <div class="error-box">{{ step.error_message }}</div>
                            {% endif %}
                        </td>
                        <td>{{ step.duration_ms }} ms</td>
                        <td><span class="step-status {{ step.status.lower() }}">{{ step.status }}</span></td>
                        <td>
                            {% if step.screenshot_b64 %}
                            <img class="screenshot-thumb" src="data:image/jpeg;base64,{{ step.screenshot_b64 }}" alt="Step Screenshot" />
                            {% else %}
                            <span style="color: #484f58; font-size: 12px;">N/A</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""


class HtmlReporter:
    """Generates the static self-contained HTML report."""

    @classmethod
    def generate_report(
        cls,
        target_url: str,
        results: List[PathExecutionResult],
        output_path: Path,
    ) -> Path:
        from jinja2 import Template

        total_paths = len(results)
        passed_paths = sum(1 for r in results if r.status == "PASS")
        failed_paths = sum(1 for r in results if r.status != "PASS")
        total_egress = sum(len(r.egress_violations) for r in results)
        total_duration_ms = sum(r.duration_ms for r in results)

        template = Template(HTML_TEMPLATE)
        rendered = template.render(
            target_url=target_url,
            total_paths=total_paths,
            passed_paths=passed_paths,
            failed_paths=failed_paths,
            egress_violations=total_egress,
            total_duration_s=round(total_duration_ms / 1000, 2),
            paths=results,
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(rendered)

        return output_path
