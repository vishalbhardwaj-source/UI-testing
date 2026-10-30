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

## 🚀 Quick Start & Installation

> 📖 **Full Installation & Step-by-Step Execution Guide:** See **[docs/RUN_GUIDE.md](docs/RUN_GUIDE.md)** for complete setup, virtual environment, and offline deployment details.

### 1. Installation
```bash
# Install Python packages
python -m pip install -r requirements.txt

# Download version-pinned sandboxed browser binaries
python -m playwright install chromium ffmpeg
```

### 2. Test Any URL Directly
```bash
# Run against a local development server or staging URL:
python -m uitest_engine.cli run --url "http://localhost:3000"

# Run in headed mode (view browser on screen):
python -m uitest_engine.cli run --url "http://localhost:3000" --headed
```

---

## 💻 Testing a Codebase Saved on Your Local Machine

You can easily test any web application running on your laptop (React, Next.js, Vite, Angular, Vue, Django, Rails, FastAPI, etc.):

### Step 1: Start Your Local Web Application
In your application's project directory, start your normal development server:
```powershell
# Examples:
npm run dev              # Vite / Next.js / Nuxt (usually on localhost:3000 or localhost:5173)
ng serve                 # Angular (usually on localhost:4200)
python -m uvicorn app:app --port 8000   # FastAPI
python manage.py runserver              # Django
```

### Step 2: Run the UI Testing Model Against Your Local Port
In this repository directory (`UI testing model`), run:
```powershell
# Fast smoke and DOM health verification:
python -m uitest_engine.cli run --url "http://localhost:3000"

# Watch the browser execute live in a visible window:
python -m uitest_engine.cli run --url "http://localhost:3000" --headed
```

---

## 🔐 Authenticated Testing with Login Credentials

The system supports automated login, session token capture, and multi-step authenticated workflow testing without risking credentials.

### How to Supply Credentials Securely

Never commit real credentials to git! Supply credentials using either method below:

#### Method A: Git-Ignored `.secrets/auth.json` (Recommended)
Create `.secrets/auth.json` (already ignored in `.gitignore`):
```json
{
  "username": "tester@example.com",
  "password": "YourSecurePassword123!",
  "login_url": "http://localhost:3000/login",
  "username_selector": "input[name='email']",
  "password_selector": "input[name='password']",
  "submit_selector": "button[type='submit']",
  "success_selector": "[data-testid='dashboard']"
}
```

#### Method B: Environment Variables
```powershell
$env:UI_TEST_USERNAME = "tester@example.com"
$env:UI_TEST_PASSWORD = "YourSecurePassword123!"
```

### Run Authenticated Tests
When credentials are provided, the engine logs in once, caches session cookies/storage, and runs all subsequent test journeys as the authenticated user:
```powershell
python -m uitest_engine.cli run --url "http://localhost:3000" --auth-file ".secrets/auth.json"
```

> **Zero Secret Leak Guarantee:** Passwords, Bearer tokens, and JWTs are automatically stripped from all traces, DOM snapshots, network logs, and HTML reports by the built-in `Sanitizer`.

---

### 3. Run Egress Security Verification
Prove that non-allowlisted outbound traffic is blocked:
```bash
python -m uitest_engine.cli verify-egress
```

### 4. Execute Full Automated Test Suite
Verify all framework components, live browser journeys, and security checks:
```bash
python -m pytest tests/ -v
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
