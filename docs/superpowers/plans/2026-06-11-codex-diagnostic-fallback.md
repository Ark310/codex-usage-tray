# Codex Diagnostic Fallback Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `UsageMonitorForCodex.exe` detect Codex install/auth problems and guide the user to recovery instead of showing raw app-server errors.

**Architecture:** Add a small diagnostics layer around the existing Codex CLI and app-server client. Keep usage fetching in `codex_rpc.py`, CLI discovery in `codex_cli.py`, and popup rendering in `popup.py`/`popup.js`.

**Tech Stack:** Python 3.12, pytest/unittest, PyInstaller, pywebview.

---

### Task 1: CLI Diagnostics

**Files:**
- Modify: `usage_monitor_for_codex/codex_cli.py`
- Test: `tests/test_codex_cli.py`

- [ ] Add tests for `login_status()` returning logged-in, not-logged-in, and command failure states.
- [ ] Implement `login_status()` using the discovered Codex executable and `codex login status`.
- [ ] Add helpers for `login_command()` and `launch_login()` so UI code does not build shell strings.
- [ ] Run `python -m pytest tests/test_codex_cli.py -q`.

### Task 2: Guided App-Server Errors

**Files:**
- Modify: `usage_monitor_for_codex/codex_rpc.py`
- Test: `tests/test_codex_rpc.py`

- [ ] Add tests that app-server auth failures become a structured `login_required` error.
- [ ] Add tests that missing CLI produces a structured `codex_missing` error.
- [ ] Implement bounded user-facing error dictionaries with `action`, `command`, and `details`.
- [ ] Run `python -m pytest tests/test_codex_rpc.py -q`.

### Task 3: Popup Login Button

**Files:**
- Modify: `usage_monitor_for_codex/popup.py`
- Modify: `usage_monitor_for_codex/popup/popup.html`
- Modify: `usage_monitor_for_codex/popup/popup.js`
- Test: `tests/test_popup.py`

- [ ] Add snapshot tests for error action data passed to JavaScript.
- [ ] Add a popup API method that launches Codex login through `codex.cmd login`.
- [ ] Show an action button only when the status contains `action: "login"`.
- [ ] Run `python -m pytest tests/test_popup.py -q`.

### Task 4: Documentation and Verification

**Files:**
- Modify: `README-CODEX.md`

- [ ] Document the one-click diagnostic flow and `codex.cmd login` fallback.
- [ ] Run `python -m pytest tests/test_codex_cli.py tests/test_codex_rpc.py tests/test_popup.py -q`.
- [ ] Run `python -m pytest tests -q`.
- [ ] Run `python build.py codex`.
