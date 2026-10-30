# Air-Gapped UI Workflow Testing Engine (`uitest-model`)

An automated UI testing and state machine verification system that runs **100% locally on your laptop** with **air-gapped security parity** matching `offtest`. It drives real headless browsers through exhaustive user workflows, verifies state transitions, tests validation boundaries, checks draft persistence and race conditions, and generates self-contained local reports.

---

## 🛡️ Security Architecture

| Security Control | Implementation |
| :--- | :--- |
| **Air-Gap / Default-Deny Egress** | `EgressGuard` route interceptor blocks all non-allowlisted network calls (`0.0.0.0/0` blocked; only `127.0.0.1` and `localhost` allowed). Rejects cloud metadata endpoints (`169.254.169.254`). |
| **Hardened Browser Profile** | Pinned Chromium launch with telemetry, background networking, sync, extensions, safe browsing pings, and remote component updates disabled. |
| **Secret Sanitization** | `Sanitizer` automatically scrubs Bearer tokens, JWTs, API keys, basic auth, and passwords from logs, traces, DOM dumps, and reports. |
| **Tamper-Evident Audit Log** | `AuditLogger` records SHA-256 integrity digests for all executed runs and reports in append-only JSONL format. |
| **Zero Inbound Ports** | Reports are generated as static, standalone HTML files with embedded base64 screenshots opened directly from disk. |

---

## 🔄 Exhaustive State Machine Path Generation

Rather than testing one linear happy path, the engine decomposes multi-step forms and wizards into a **Finite State Machine (FSM)** and synthesizes 5 deterministic test suites:

1. **Happy Path:** Traverses all valid steps, fills required data, and completes submission.
2. **Validation Boundary Suite:** Systematically tests every step with empty fields, invalid values, and boundary values, asserting that UI error states or disabled controls block progression.
3. **Reversal Integrity Suite:** Advances to later steps, steps backward to earlier steps, mutates fields, and re-advances to verify state retention without crash.
4. **Draft Persistence Suite:** Partially fills the form, reloads the page, and verifies state preservation or clean recovery.
5. **Double-Submit Race Suite:** Tests submit button debouncing and idempotency to prevent duplicate requests.

---

## 🚀 Quick Start & CLI Usage

### 1. Run Egress Security Verification
Prove that non-allowlisted outbound traffic is blocked:
```bash
python -m uitest_engine.cli verify-egress
```

### 2. Preview Exhaustive Test Plan
Preview all synthesized state machine paths without launching the browser:
```bash
python -m uitest_engine.cli plan
```

### 3. Execute End-to-End Test Run
Run the test suites against your local target:
```bash
python -m uitest_engine.cli run --env local_dev
```

### 4. Run Framework Self-Tests
Verify the engine components:
```bash
python -m pytest tests/
```

---

## 📁 Project Structure

```
ui-testing-model/
├── config/
│   └── environments.json       # Non-secret environment profiles & network allowlists
├── docs/
│   └── BLUEPRINT.md            # Comprehensive architecture blueprint & threat model
├── uitest_engine/
│   ├── cli.py                  # Orchestrator CLI with pre-flight checks and lockfile
│   ├── config.py               # Pydantic schema validation for environments
│   ├── graph/
│   │   ├── models.py           # State machine, form step, and action models
│   │   └── path_generator.py   # 5-suite deterministic path synthesis engine
│   ├── parser/
│   │   └── offtest_adapter.py  # Ingests offtest evidence.json and JSON schemas
│   ├── runner/
│   │   ├── browser.py          # Hardened, air-gapped Playwright launcher
│   │   └── executor.py         # Step-by-step action runner with screenshot capture
│   ├── reporter/
│   │   └── html_report.py      # Self-contained standalone HTML reporter
│   └── security/
│       ├── audit.py            # SHA-256 run ledger and attestation
│       ├── egress_guard.py     # Default-deny route filter
│       └── sanitizer.py        # Token, password, and canary secret scrubber
└── tests/                      # Framework verification test suite
```
