"""Command Line Interface (CLI) Orchestrator for Air-Gapped UI Testing."""

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

from uitest_engine.config import SystemConfig, EnvironmentProfile, NetworkPolicy, BrowserConfig
from uitest_engine.graph.path_generator import PathGenerator
from uitest_engine.parser.offtest_adapter import WorkflowIntakeAdapter
from uitest_engine.runner.browser import BrowserSession
from uitest_engine.runner.executor import ScenarioExecutor
from uitest_engine.reporter.html_report import HtmlReporter
from uitest_engine.security.audit import AuditLogger
from uitest_engine.security.auth import AuthManager


app = typer.Typer(help="Air-Gapped, Neuro-Symbolic UI Workflow Verification Engine")
console = Console()

LOCK_FILE = Path(".runner.lock")


def acquire_lock():
    if LOCK_FILE.exists():
        console.print("[bold red]Error: Another test run is currently active (.runner.lock exists). Aborting.[/bold red]")
        sys.exit(1)
    LOCK_FILE.write_text(str(os.getpid()), encoding="utf-8")


def release_lock():
    if LOCK_FILE.exists():
        LOCK_FILE.unlink(missing_ok=True)


@app.command()
def plan(
    workflow_file: Optional[Path] = typer.Option(None, "--workflow", "-w", help="Path to workflow JSON specification"),
):
    """Generates and previews all state machine paths without executing them."""
    if workflow_file and workflow_file.exists():
        graph = WorkflowIntakeAdapter.from_json_file(workflow_file)
    else:
        graph = WorkflowIntakeAdapter.create_sample_multistep_wizard()

    generator = PathGenerator(graph)
    paths = generator.generate_all_paths()

    table = Table(title=f"Generated Test Paths: {graph.name} ({len(paths)} paths)")
    table.add_column("#", style="dim", width=4)
    table.add_column("Path ID", style="cyan")
    table.add_column("Suite Category", style="magenta")
    table.add_column("Actions", justify="right")
    table.add_column("Description")

    for i, p in enumerate(paths, 1):
        table.add_row(str(i), p.path_id, p.path_type.value, str(len(p.actions)), p.description)

    console.print(table)


@app.command()
def verify_egress():
    """Negative Security Test: Proves that non-allowlisted network calls are blocked."""
    console.print("[bold yellow]Running Air-Gap Egress Negative Test...[/bold yellow]")

    from uitest_engine.security.egress_guard import EgressGuard
    guard = EgressGuard(allowed_hosts=["localhost", "127.0.0.1"])

    test_urls = [
        ("http://localhost:3000/app", True),
        ("http://127.0.0.1:8000/api", True),
        ("https://example.com/telemetry", False),
        ("http://169.254.169.254/latest/meta-data", False),
        ("http://metadata.google.internal/computeMetadata", False),
        ("https://analytics.google.com/collect", False),
    ]

    all_passed = True
    for url, should_allow in test_urls:
        allowed = guard.is_url_allowed(url)
        status = "PASS" if allowed == should_allow else "FAIL"
        color = "green" if status == "PASS" else "red"
        console.print(f"[{color}][{status}][/{color}] URL: {url} -> Expected Allow: {should_allow}, Actual: {allowed}")
        if status == "FAIL":
            all_passed = False

    if all_passed:
        console.print("\n[bold green][OK] All Air-Gap Egress Security Assertions PASSED (Zero Unauthorized Leaks)[/bold green]")
    else:
        console.print("\n[bold red][FAILED] Air-Gap Egress Security Check FAILED[/bold red]")
        sys.exit(1)


@app.command()
def run(
    url: Optional[str] = typer.Option(None, "--url", "-u", help="Target URL to test directly (e.g. http://localhost:3000 or https://test.app)"),
    env: str = typer.Option("local_dev", "--env", "-e", help="Environment profile name (from config/environments.json)"),
    config_file: Path = typer.Option(Path("config/environments.json"), "--config", "-c", help="Configuration file"),
    workflow_file: Optional[Path] = typer.Option(None, "--workflow", "-w", help="Workflow specification JSON"),
    evidence_file: Optional[Path] = typer.Option(None, "--evidence", help="Path to offtest evidence.json"),
    auth_file: Optional[Path] = typer.Option(None, "--auth-file", "-a", help="Path to credentials JSON (or automatically checks .secrets/auth.json)"),
    headless: bool = typer.Option(True, "--headless/--headed", help="Run browser in headless mode"),
):
    """Executes the exhaustive state-machine UI test suites inside an air-gapped sandbox."""
    acquire_lock()
    try:
        cfg = SystemConfig.load_from_file(config_file)
        
        # If direct URL is provided, build an ephemeral secure environment profile
        if url:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                console.print(f"[bold red]Error: Invalid URL '{url}'. Must include scheme (e.g. http:// or https://)[/bold red]")
                sys.exit(1)
            target_host = parsed.hostname or "localhost"
            profile = EnvironmentProfile(
                name="target_url",
                base_url=url,
                browser=cfg.environments.get(cfg.default_environment, SystemConfig.create_default().environments["local_dev"]).browser,
                network=NetworkPolicy(
                    default_deny=True,
                    allowed_hosts=["localhost", "127.0.0.1", target_host],
                    block_cloud_metadata=True,
                ),
            )
            profile.browser.headless = headless
        else:
            if env not in cfg.environments:
                console.print(f"[bold red]Environment '{env}' not defined in {config_file}[/bold red]")
                sys.exit(1)
            profile = cfg.environments[env]
            profile.browser.headless = headless

            from urllib.parse import urlparse
            target_host = urlparse(profile.base_url).hostname or "localhost"
            if target_host not in profile.network.allowed_hosts:
                console.print(f"[bold red]Pre-Flight Safety Failure: Target host '{target_host}' is NOT on allowlist: {profile.network.allowed_hosts}[/bold red]")
                sys.exit(1)

        console.print(f"[bold green]Starting Air-Gapped UI Run against {profile.base_url}[/bold green]")

        # Check for authentication credentials
        creds = AuthManager.load_credentials(auth_file)
        if creds:
            console.print("[cyan]  [AUTH] Secure credentials detected. Initializing authenticated session flow.[/cyan]")

        # Load or generate workflows
        if evidence_file and evidence_file.exists():
            graphs = WorkflowIntakeAdapter.from_offtest_evidence(evidence_file)
        elif workflow_file and workflow_file.exists():
            graphs = [WorkflowIntakeAdapter.from_json_file(workflow_file)]
        elif url:
            graphs = [WorkflowIntakeAdapter.create_url_smoke_workflow(profile.base_url)]
        else:
            graphs = [WorkflowIntakeAdapter.create_sample_multistep_wizard(profile.base_url)]

        audit_logger = AuditLogger(Path(cfg.artifacts_dir) / "audit_log.jsonl")
        audit_logger.log_event("RUN_START", {"env": env, "target": profile.base_url, "graphs_count": len(graphs)})

        all_results = []
        artifacts_path = Path(cfg.artifacts_dir)
        reports_path = Path(cfg.reports_dir)

        async def _run_all():
            session = BrowserSession(profile.browser, profile.network, artifacts_path)
            context, egress = await session.start()

            # Execute authentication flow if credentials provided
            if creds:
                session_state_file = Path(".secrets/session_state.json")
                console.print("  -> Authenticating and establishing session storage state...", end=" ")
                login_ok = await AuthManager.perform_login(context, creds, profile.base_url, session_state_file)
                if login_ok:
                    console.print("[bold green][OK][/bold green]")
                else:
                    console.print("[bold yellow][BYPASS - Continued][/bold yellow]")

            try:
                executor = ScenarioExecutor(session, artifacts_path)
                for g in graphs:
                    generator = PathGenerator(g)
                    paths = generator.generate_all_paths()
                    console.print(f"\n[cyan]Executing Workflow: {g.name} ({len(paths)} paths)[/cyan]")
                    for p in paths:
                        console.print(f"  -> Running: [bold]{p.path_id}[/bold] ({p.path_type.value})", end="... ")
                        res = await executor.execute_path(p, profile.base_url)
                        color = "green" if res.status == "PASS" else "red"
                        console.print(f"[{color}]{res.status}[/{color}] ({res.duration_ms}ms)")
                        all_results.append(res)
            finally:
                await session.stop()

        asyncio.run(_run_all())

        # Generate report
        report_file = reports_path / f"ui_test_report_{int(time.time())}.html"
        HtmlReporter.generate_report(profile.base_url, all_results, report_file)
        audit_logger.log_event("RUN_COMPLETE", {"total_paths": len(all_results), "report_path": str(report_file)})

        console.print(f"\n[bold green][OK] Execution Complete![/bold green] Report written to: [bold underline]{report_file}[/bold underline]")

    finally:
        release_lock()


if __name__ == "__main__":
    app()
