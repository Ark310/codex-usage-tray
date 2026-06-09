# Codex Usage Monitor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a separate `UsageMonitorForCodex.exe` Windows tray app that mirrors the Claude usage monitor while reading Codex subscription quota from Codex app-server JSON-RPC.

**Architecture:** Copy the existing Claude package into a Codex-specific package, then isolate all Codex-specific CLI discovery, app-server JSON-RPC, and rate-limit normalization in `codex_cli.py` and `codex_rpc.py`. Keep tray, popup, settings, cache, idle handling, autostart, and PyInstaller packaging structurally close to the existing app.

**Tech Stack:** Python 3.10+, `requests`, `Pillow`, `pystray`, `pywebview`, PyInstaller, unittest/pytest-compatible tests.

---

### Task 1: Codex CLI Discovery Tests

**Files:**
- Create: `tests/test_codex_cli.py`
- Create: `usage_monitor_for_codex/codex_cli.py`

- [ ] **Step 1: Write failing tests for CLI discovery**

Add tests that assert `.cmd` is preferred over `.ps1`, `APPDATA\npm\codex.cmd` is used as a fallback, and version parsing accepts `codex-cli 1.2.3` and `1.2.3`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_codex_cli.py -q`

Expected: import failure for `usage_monitor_for_codex`.

- [ ] **Step 3: Implement `codex_cli.py`**

Create functions and constants:

```python
CODEX_CLI_PATH = _discover_cli_path()
PROJECT_URL = "https://github.com/openai/codex"
DOCS_URL = "https://developers.openai.com/codex"
def _discover_cli_path() -> Path: ...
def cli_version(path: Path = CODEX_CLI_PATH) -> str: ...
```

Discovery must avoid returning `.ps1` if a sibling `.cmd` or `.exe` exists.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_codex_cli.py -q`

Expected: all `test_codex_cli.py` tests pass.

### Task 2: Codex Rate-Limit Normalization

**Files:**
- Create: `tests/test_codex_rpc.py`
- Create: `usage_monitor_for_codex/codex_rpc.py`

- [ ] **Step 1: Write failing tests for normalization**

Cover:

- `rateLimitsByLimitId.codex` is preferred over top-level `rateLimits`.
- `primary.usedPercent` maps to `five_hour.utilization`.
- `secondary.usedPercent` maps to `seven_day.utilization`.
- Unix `resetsAt` seconds become ISO strings.
- Missing `secondary` produces only `five_hour`.
- `credits.balance` and `credits.granted` produce an optional `extra_usage` section.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_codex_rpc.py -q`

Expected: import failure or missing function failure.

- [ ] **Step 3: Implement pure normalization helpers**

Implement:

```python
def normalize_rate_limits(payload: dict[str, Any]) -> dict[str, Any]: ...
def normalize_account(payload: dict[str, Any] | None) -> dict[str, Any] | None: ...
```

The returned usage shape must be compatible with existing formatting helpers:

```python
{
    "five_hour": {"utilization": 42.0, "resets_at": "2026-06-09T20:00:00+00:00"},
    "seven_day": {"utilization": 65.0, "resets_at": "2026-06-12T20:00:00+00:00"},
    "plan_type": "plus",
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_codex_rpc.py -q`

Expected: all `test_codex_rpc.py` tests pass.

### Task 3: Package Scaffold

**Files:**
- Create/modify all files under `usage_monitor_for_codex/`
- Modify: `tests/test_codex_rpc.py`

- [ ] **Step 1: Copy existing Claude package structure**

Copy `usage_monitor_for_claude/` to `usage_monitor_for_codex/`.

- [ ] **Step 2: Rename public app classes and package metadata**

Rename:

- `UsageMonitorForClaude` -> `UsageMonitorForCodex`
- popup titles and identifiers from Claude to Codex
- package `__version__` remains semver-compatible

- [ ] **Step 3: Replace Claude API module usage**

Use `codex_rpc.fetch_usage()` and `codex_rpc.fetch_profile()` from cache logic. Remove token-refresh behavior based on `claude update`; Codex app-server owns auth refresh.

- [ ] **Step 4: Run targeted tests**

Run: `python -m pytest tests/test_codex_cli.py tests/test_codex_rpc.py -q`

Expected: tests pass.

### Task 4: Codex App-Server JSON-RPC Client

**Files:**
- Modify: `usage_monitor_for_codex/codex_rpc.py`
- Test: `tests/test_codex_rpc.py`

- [ ] **Step 1: Add tests for JSON-RPC request framing and error handling**

Use fake stdin/stdout process objects to assert:

- initialize request is sent before account requests.
- `account/read` and `account/rateLimits/read` are called.
- JSON-RPC error responses return a user-facing `error`.
- missing CLI returns a user-facing `error`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_codex_rpc.py -q`

Expected: missing app-server client behavior.

- [ ] **Step 3: Implement app-server client**

Implement a small client that starts `[codex_path, "app-server"]`, writes JSON-RPC requests as newline-delimited JSON, reads newline-delimited JSON responses, and exposes:

```python
def fetch_usage() -> dict[str, Any]: ...
def fetch_profile() -> dict[str, Any] | None: ...
```

Return normalized data on success and `{"error": "..."}`
on expected failures.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_codex_rpc.py -q`

Expected: tests pass.

### Task 5: UI and Text Adaptation

**Files:**
- Modify: `usage_monitor_for_codex/app.py`
- Modify: `usage_monitor_for_codex/popup.py`
- Modify: `usage_monitor_for_codex/tray_icon.py`
- Modify: `usage_monitor_for_codex/settings.py`
- Modify: `usage_monitor_for_codex/i18n.py`
- Modify: `locale/en.json`

- [ ] **Step 1: Update app names and menu links**

Use `Usage Monitor for Codex`, `Codex usage`, `Codex CLI`, OpenAI Codex docs, and OpenAI Codex repository links.

- [ ] **Step 2: Set Codex settings filename**

Use `codex-usage-monitor-settings.json`, searching next to the EXE and in `~/.codex`.

- [ ] **Step 3: Set tray glyph**

Use `X` or `Cx` as the temporary Codex glyph while preserving two progress bars.

- [ ] **Step 4: Run UI-adjacent tests**

Run: `python -m pytest tests/test_formatting.py tests/test_popup.py tests/test_settings.py -q`

Expected: existing tests still pass for shared behavior, or Codex-specific test expectations are updated.

### Task 6: Build Files and Entry Point

**Files:**
- Create: `usage_monitor_for_codex.spec`
- Modify: `build.py`
- Create/modify: `version_info_codex.py`
- Create: `usage_monitor_for_codex.ico` if a copied temporary icon is used

- [ ] **Step 1: Add PyInstaller spec**

Point analysis to `usage_monitor_for_codex/__main__.py`, include Codex popup assets, and name output `UsageMonitorForCodex`.

- [ ] **Step 2: Update build script**

Allow:

```powershell
python build.py claude
python build.py codex
python build.py
```

Default `python build.py` may build Codex first for this task or both apps if cheap.

- [ ] **Step 3: Run import smoke test**

Run: `python -m usage_monitor_for_codex --help` if supported, otherwise `python -c "import usage_monitor_for_codex; print(usage_monitor_for_codex.__version__)"`

Expected: command exits 0.

### Task 7: Documentation

**Files:**
- Create: `README-CODEX.md`
- Modify: `README.md` if it should link to the Codex app
- Modify/create Codex docs under `docs/`

- [ ] **Step 1: Document quick start**

Include Windows requirement, Codex login requirement, and how to run/build.

- [ ] **Step 2: Document caveat**

State that the app uses Codex local app-server JSON-RPC and monitors subscription limits, not OpenAI API billing.

- [ ] **Step 3: Document settings**

State the settings file name and search locations.

### Task 8: Full Verification

**Files:**
- All created/modified files

- [ ] **Step 1: Run focused tests**

Run: `python -m pytest tests/test_codex_cli.py tests/test_codex_rpc.py -q`

Expected: pass.

- [ ] **Step 2: Run existing test suite**

Run: `python -m pytest tests -q`

Expected: pass or report exact failures caused by environment/package assumptions.

- [ ] **Step 3: Build Codex executable**

Run: `python build.py codex`

Expected: `dist/UsageMonitorForCodex.exe` exists.

- [ ] **Step 4: Report final status**

Report files changed, verification commands, failures if any, and location of the built EXE.
