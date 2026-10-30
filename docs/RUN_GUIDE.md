# Complete Setup & Execution Guide (`uitest-model`)

This guide provides step-by-step instructions for installing dependencies, setting up the environment, and executing the **Air-Gapped UI Testing Model** on your laptop.

---

## 📋 1. Prerequisites

Before starting, ensure your system has:
- **Operating System:** Windows 10/11, macOS, or Linux.
- **Python:** Python 3.10 or higher (`python --version`).
- **Disk Space:** ~500 MB for browser binaries and dependencies.
- **Git:** Git installed and configured.

---

## ⚙️ 2. Installation & Dependency Setup

### Step 2.1: Clone or Open the Repository
```powershell
cd "C:\Users\visha\Downloads\UI testing model"
```

### Step 2.2: (Recommended) Create & Activate Virtual Environment
```powershell
# Create virtual environment
python -m venv .venv

# Activate on Windows PowerShell:
.venv\Scripts\Activate.ps1

# (Or on Linux/macOS):
# source .venv/bin/activate
```

### Step 2.3: Install Python Dependencies
Install the required packages using the pinned `requirements.txt`:
```powershell
python -m pip install -r requirements.txt
```

### Step 2.4: Install Isolated Headless Browser Binaries
Playwright uses version-pinned, sandboxed browser builds rather than your daily personal browser profile. Install Chromium and FFmpeg:
```powershell
python -m playwright install chromium ffmpeg
```

> **Why this matters for security:** The downloaded Chromium binary is isolated in your local app data directory and runs with throwaway profiles without access to your personal cookies, saved passwords, or extensions.

---

## 🚀 3. How to Run the Model

### A. Test Any URL Directly (Fast Smoke & Security Check)
You can point the engine at any web address (local development server or staging site):

```powershell
# Test a local dev server
python -m uitest_engine.cli run --url "http://localhost:3000"

# Test a specific local port
python -m uitest_engine.cli run --url "http://127.0.0.1:8000"

# Test an external staging URL
python -m uitest_engine.cli run --url "https://staging.internal.domain"
```

### B. Run in Headed Mode (Watch the Browser Live)
By default, the engine runs in headless mode. Add `--headed` to watch the automated browser open and navigate on your screen:
```powershell
python -m uitest_engine.cli run --url "http://localhost:3000" --headed
```

### C. Test with a Structured Multi-Step Form Workflow
To test complex forms, wizards, and validation logic, specify a workflow specification JSON file:
```powershell
python -m uitest_engine.cli run --url "http://localhost:3000" --workflow "config/workflows/my_wizard.json"
```

### D. Preview Test Paths Without Launching the Browser (Dry-Run)
Inspect the generated state machine paths (happy path, validation bounds, reversals, draft persistence, double-submit):
```powershell
python -m uitest_engine.cli plan
```

### E. Verify Air-Gap Egress Protection
Run a negative security check to confirm that un-allowlisted outbound network calls and cloud metadata endpoints are strictly blocked:
```powershell
python -m uitest_engine.cli verify-egress
```

### F. Testing with Authenticated Login Credentials
If your application requires a logged-in user, provide credentials securely:

1. Create a git-ignored `.secrets/auth.json` file:
   ```json
   {
     "username": "tester@example.com",
     "password": "YourPassword123!",
     "login_url": "http://localhost:3000/login",
     "username_selector": "input[name='email']",
     "password_selector": "input[name='password']",
     "submit_selector": "button[type='submit']",
     "success_selector": "[data-testid='dashboard-header']"
   }
   ```
2. Execute the authenticated test run:
   ```powershell
   python -m uitest_engine.cli run --url "http://localhost:3000" --auth-file ".secrets/auth.json"
   ```
   The engine logs in on a fresh page, captures session cookies and `localStorage` to `.secrets/session_state.json`, and runs all tests as the authenticated user. All credentials and tokens are scrubbed from HTML reports by `Sanitizer`.

---

## 💻 3.1 Step-by-Step: Testing a Codebase on Your Local Laptop

To test any existing repository saved on your machine (e.g. `C:\Users\...\my-app`):

1. **Open a terminal in your application repository** and start the development server:
   ```powershell
   cd "C:\path\to\your\application"
   npm run dev      # or: python manage.py runserver, uvicorn main:app --reload, etc.
   ```
2. Note the local port it is listening on (e.g. `http://localhost:3000` or `http://127.0.0.1:8000`).
3. **Open a second terminal in `UI testing model`** and run the test command:
   ```powershell
   cd "C:\Users\visha\Downloads\UI testing model"
   python -m uitest_engine.cli run --url "http://localhost:3000"
   ```
4. **Watch in headed mode (optional):**
   ```powershell
   python -m uitest_engine.cli run --url "http://localhost:3000" --headed
   ```
5. **Open the report:**
   ```powershell
   Get-ChildItem reports\*.html | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | ForEach-Object { Start-Process $_.FullName }
   ```

---

## 🧪 4. Running the Full Automated Test Suite

To run all framework unit tests, live browser journey tests, and security tests in one command:

```powershell
# Run all tests with verbose output
python -m pytest tests/ -v

# Run only the live Angular News application journeys
python -m pytest tests/test_angular_news_workflows.py -v -s

# Run only the live GST-Credit SaaS application journeys
python -m pytest tests/test_gst_credit_workflows.py -v -s
```

---

## 📊 5. Viewing & Inspecting Reports

Every run outputs a self-contained, air-gapped HTML report to the `reports/` folder.

### Open the Latest Report
```powershell
# Windows PowerShell command to launch the newest report in your browser:
Get-ChildItem reports\*.html | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | ForEach-Object { Start-Process $_.FullName }
```

### What the Report Contains:
- **Zero Inbound Ports:** The report is a standalone `.html` file that opens directly from your local disk without spinning up an insecure web server.
- **Embedded Screenshots:** Failure states and milestone actions are saved as embedded base64 images.
- **Sanitized Logs:** All Authorization headers, passwords, and tokens are scrubbed by `Sanitizer`.
- **Egress Violations Ledger:** Lists any third-party analytics, ads, or unauthorized external requests intercepted and killed by `EgressGuard`.

---

## 🔒 6. Truly Air-Gapped / Offline Workstations

If you need to deploy this engine on a completely air-gapped laptop with **zero internet connection**:

1. **On an internet-connected machine**, download the wheels and browser binaries:
   ```powershell
   pip download -r requirements.txt -d ./offline_wheels
   ```
2. Copy the project folder and `./offline_wheels` onto a USB drive / local folder on the air-gapped machine.
3. **On the air-gapped machine**, install without network access:
   ```powershell
   pip install --no-index --find-links=./offline_wheels -r requirements.txt
   ```
4. Copy the browser binaries from `%LOCALAPPDATA%\ms-playwright` into the target machine's `%LOCALAPPDATA%\ms-playwright` directory.

---

## ❓ 7. Troubleshooting

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| `Pre-Flight Safety Failure: Target host not on allowlist` | You passed a target URL not listed in `config/environments.json`. | Use `--url <TARGET_URL>` directly, or add the domain to `allowed_hosts` in `config/environments.json`. |
| `Another test run is currently active (.runner.lock exists)` | A previous run was interrupted before releasing the lockfile. | Delete the lockfile: `Remove-Item .runner.lock`. |
| `Timeout 30000ms exceeded waiting for locator` | Element selector did not appear within timeout window. | Check if the target page took longer to load or if the element selector changed. Increase `timeout_ms` in `config/environments.json`. |
| `UnicodeEncodeError: 'charmap' codec can't encode...` | Windows console code page cannot display certain Unicode symbols. | The engine uses ASCII-safe indicators (`[PASS]`, `[OK]`, `[FAILED]`). Ensure your PowerShell window is using UTF-8: `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`. |
