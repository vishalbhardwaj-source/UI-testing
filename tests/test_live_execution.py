"""End-to-End Live Execution Test: Spins up a local test server and runs the browser engine."""

import asyncio
import http.server
import socketserver
import threading
import time
from pathlib import Path
import pytest

from uitest_engine.config import BrowserConfig, NetworkPolicy
from uitest_engine.graph.path_generator import PathGenerator
from uitest_engine.parser.offtest_adapter import WorkflowIntakeAdapter
from uitest_engine.runner.browser import BrowserSession
from uitest_engine.runner.executor import ScenarioExecutor
from uitest_engine.reporter.html_report import HtmlReporter

MOCK_WIZARD_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>SaaS Resource Wizard</title>
    <style>
        .step { display: none; }
        .step.active { display: block; }
        .error { color: red; font-size: 12px; }
    </style>
</head>
<body>
    <h1>SaaS Resource Wizard</h1>

    <!-- Step 1 -->
    <div id="step-general" class="step active" data-testid="step-general">
        <h2>General Information</h2>
        <label>Resource Name: <input id="resourceName" name="resourceName" type="text" /></label>
        <span id="err-name" class="error"></span><br/><br/>
        <label>Environment:
            <select id="envType" name="envType">
                <option value="">Select...</option>
                <option value="staging">Staging</option>
                <option value="production">Production</option>
            </select>
        </label>
        <span id="err-env" class="error"></span><br/><br/>
        <button id="btn-next-1" onclick="goStep2()">Next</button>
    </div>

    <!-- Step 2 -->
    <div id="step-config" class="step" data-testid="step-config">
        <h2>Configuration Parameters</h2>
        <label>Threshold Limit: <input id="threshold" name="threshold" type="number" /></label>
        <span id="err-threshold" class="error"></span><br/><br/>
        <label><input type="checkbox" name="autoReconcile" id="autoReconcile" /> Auto Reconcile</label><br/><br/>
        <button id="btn-back-2" onclick="goStep1()">Back</button>
        <button id="btn-next-2" onclick="goStep3()">Next</button>
    </div>

    <!-- Step 3 -->
    <div id="step-review" class="step" data-testid="step-review">
        <h2>Review & Confirm</h2>
        <p>Ready to submit.</p>
        <button id="btn-back-3" onclick="goStep2()">Back</button>
        <button id="btn-submit" onclick="submitForm()">Submit</button>
    </div>

    <div id="success" style="display:none;" data-testid="wizard-success">
        <h2>Success! Pipeline Created.</h2>
    </div>

    <script>
        function goStep1() {
            document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
            document.getElementById('step-general').classList.add('active');
        }
        function goStep2() {
            const name = document.getElementById('resourceName').value.trim();
            const env = document.getElementById('envType').value;
            let valid = true;
            if (!name) {
                document.getElementById('resourceName').setAttribute('aria-invalid', 'true');
                valid = false;
            } else {
                document.getElementById('resourceName').removeAttribute('aria-invalid');
            }
            if (!env) {
                document.getElementById('envType').setAttribute('aria-invalid', 'true');
                valid = false;
            } else {
                document.getElementById('envType').removeAttribute('aria-invalid');
            }
            if (valid) {
                document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
                document.getElementById('step-config').classList.add('active');
            }
        }
        function goStep3() {
            const thresh = document.getElementById('threshold').value.trim();
            if (!thresh || parseInt(thresh) < 0) {
                document.getElementById('threshold').setAttribute('aria-invalid', 'true');
                return;
            }
            document.getElementById('threshold').removeAttribute('aria-invalid');
            document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
            document.getElementById('step-review').classList.add('active');
        }
        let submitted = false;
        function submitForm() {
            if (submitted) return;
            submitted = true;
            document.getElementById('btn-submit').disabled = true;
            document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
            document.getElementById('success').style.display = 'block';
        }
    </script>
</body>
</html>
"""


class MockHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(MOCK_WIZARD_HTML.encode("utf-8"))

    def log_message(self, format, *args):
        pass  # Suppress console logging


@pytest.fixture(scope="module")
def mock_server():
    server = socketserver.TCPServer(("127.0.0.1", 9922), MockHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield "http://127.0.0.1:9922"
    server.shutdown()


@pytest.mark.anyio
async def test_live_workflow_execution(mock_server, tmp_path):
    browser_cfg = BrowserConfig(headless=True, record_video=False, record_trace=False)
    net_policy = NetworkPolicy(allowed_hosts=["127.0.0.1", "localhost"])
    artifacts_dir = tmp_path / "artifacts"
    reports_dir = tmp_path / "reports"

    session = BrowserSession(browser_cfg, net_policy, artifacts_dir)
    await session.start()

    try:
        graph = WorkflowIntakeAdapter.create_sample_multistep_wizard(mock_server)
        generator = PathGenerator(graph)
        paths = generator.generate_all_paths()

        executor = ScenarioExecutor(session, artifacts_dir)

        # Run Happy Path
        happy_path = next(p for p in paths if p.path_type.value == "happy_path")
        happy_res = await executor.execute_path(happy_path, mock_server)
        print("\nSTEP RESULTS:", [(s.action_type, s.status, s.error_message) for s in happy_res.step_results])
        assert happy_res.status == "PASS"

        # Run a Validation Boundary Path
        val_path = next(p for p in paths if p.path_type.value == "validation_boundary")
        val_res = await executor.execute_path(val_path, mock_server)
        assert val_res.status == "PASS"

        # Generate HTML report
        report_file = reports_dir / "test_report.html"
        HtmlReporter.generate_report(mock_server, [happy_res, val_res], report_file)
        assert report_file.exists()
        assert report_file.stat().st_size > 1000

    finally:
        await session.stop()
