# Automated UI Tester: Blueprint

Version 1.0 · Planning & Architecture Specification

---

## 0. How to read this document

This blueprint describes **what to build, in what order, and why**, for an automated UI testing system that runs **entirely on your own laptop**. It covers every component, every pipeline, every build step, and a security model designed to keep the system contained.

---

## 1. Goals, non-goals and assumptions

### 1.1 Goals
1. Automatically drive a real browser through your web application's user flows and verify behavior.
2. Catch visual regressions, accessibility problems, broken navigation and failed user journeys.
3. Run on demand and on a local schedule, with no reliance on external services.
4. Produce clear, shareable reports with screenshots, videos and traces for every failure.
5. Be safe to run on a personal laptop: contained, auditable, and free of secret leakage.

### 1.2 Non-goals (for v1)
- Load or performance testing at scale.
- Native mobile app testing (mobile *web* via device emulation is in scope).
- Testing against production systems with real user data.
- Cloud or CI hosting (the design keeps this possible later, but it is out of scope now).

---

## 2. Architecture at a glance

```
┌────────────────────────── YOUR LAPTOP ──────────────────────────┐
│                                                                 │
│  Developer / Scheduler                                          │
│        │  (CLI command)                                         │
│        ▼                                                        │
│  ┌──────────────┐   reads    ┌───────────────────────┐          │
│  │ Orchestrator │──────────▶ │ Config + Env profiles │          │
│  │  (CLI/Runner)│            └───────────────────────┘          │
│  └──────┬───────┘                                               │
│         │ spawns (isolated, least privilege)                    │
│         ▼                                                       │
│  ┌─────────────────────── SANDBOX ───────────────────────┐      │
│  │  Test Runner ─▶ Browser Engines (headless)            │      │
│  │     │               │                                 │      │
│  │     │               ▼                                 │      │
│  │     │      Application Under Test (allowlisted only)  │      │
│  │     ▼                                                 │      │
│  │  Artifacts (screenshots, video, traces, logs)         │      │
│  └───────────────────────────────┬───────────────────────┘      │
│                                  ▼                              │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐        │
│  │ Sanitizer    │─▶│ Report Gen.  │─▶│ Local report     │        │
│  │ (redaction)  │  │              │  │ store (disk)     │        │
│  └──────────────┘  └──────────────┘  └─────────────────┘        │
│                                                                 │
│  No inbound ports · No telemetry · No cloud · Egress allowlist  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Security Model

### 3.1 Principles Applied
- **Local only**: no cloud services, no telemetry, no inbound ports.
- **Least privilege and default deny**: outbound network default-deny with explicit host allowlist (`127.0.0.1` and `localhost`).
- **No secrets in code, config, repo history, logs or artifacts**.
- **Fail closed**: if any safety check fails, the run terminates immediately.
