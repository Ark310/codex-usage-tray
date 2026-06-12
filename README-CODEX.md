# Usage Monitor for Codex

Windows tray monitor for Codex subscription usage.

This is a separate app from Usage Monitor for Claude. It keeps the same lightweight tray UI and popup workflow, but reads Codex quota data from Codex's local app-server JSON-RPC interface.

## What It Tracks

- Five-hour Codex usage
- Weekly Codex usage
- Reset times for each window
- Codex account email and plan when available
- Optional Codex credit/balance information when available

This monitors Codex subscription limits. It does not monitor OpenAI API billing or Platform API key spend.

## Requirements

- Windows 10 or Windows 11, 64-bit
- Codex CLI installed
- Codex signed in with ChatGPT subscription access

Run this before using the monitor:

```powershell
codex.cmd login
```

PowerShell may resolve `codex` to the npm `codex.ps1` shim and block it with the system execution policy. The monitor avoids that shim internally and prefers `codex.cmd` or `codex.exe`. If the app says Codex is not logged in, use the popup's **Open Codex Login** button or run `codex.cmd login` manually.

## One-Click Fallback Behavior

On startup and refresh, the app checks:

1. Codex CLI is installed.
2. A runnable Codex executable is available.
3. Codex login status is valid.
4. Codex app-server can return subscription rate limits.

If any check fails, the tray icon shows an error marker and the popup shows an actionable status instead of a raw crash. When login is missing or invalid, the popup includes an **Open Codex Login** button that launches Codex's login flow in a terminal.

## Run From Source

```powershell
python -m usage_monitor_for_codex
```

## Build EXE

```powershell
python build.py codex
```

The build creates:

```text
dist\UsageMonitorForCodex\UsageMonitorForCodex.exe
```

The Codex build uses a portable GUI folder build by default. You still start the app with one double-click on `UsageMonitorForCodex.exe`; keep the rest of the folder next to it. PyInstaller builds remain available for diagnostics with `python build.py codex-pyinstaller` and `python build.py codex-onefile`, but the default build avoids both the PyInstaller windowed-loader ordinal error and the console window from PyInstaller's console launcher.

## Settings

Create `codex-usage-monitor-settings.json` with only the keys you want to override.

The app searches:

1. Next to `UsageMonitorForCodex.exe`, or the project root when running from source
2. `%CODEX_HOME%\codex-usage-monitor-settings.json` if `CODEX_HOME` is set
3. `%USERPROFILE%\.codex\codex-usage-monitor-settings.json`

## Protocol Caveat

The app uses `codex app-server --stdio` and calls:

- `account/read`
- `account/rateLimits/read`

This is documented in the OpenAI Codex repository, but the app-server API can evolve. The Codex protocol client is isolated in `usage_monitor_for_codex/codex_rpc.py` so future changes stay contained.

## Disclaimer

This is an independent implementation. It is not created, endorsed, or officially supported by OpenAI.
