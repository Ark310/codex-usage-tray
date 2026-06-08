# Codex Usage Monitor Design

Date: 2026-06-08

## Goal

Create a separate Windows tray application that mirrors Usage Monitor for Claude, but tracks Codex subscription usage through Codex's local app-server JSON-RPC interface. The app must stay lightweight, portable, and auditable, with the Codex-specific usage and authentication boundary isolated from the tray, popup, settings, alert, and build code.

## Existing App Context

The current project is a Python Windows tray application packaged with PyInstaller. It renders a taskbar icon with two usage bars, opens a WebView popup, adapts polling to user activity, supports threshold/reset/startup event commands, and keeps the credential/API boundary isolated in `usage_monitor_for_claude/api.py`.

For Claude, usage data comes from `~/.claude/.credentials.json` plus Anthropic OAuth usage/profile endpoints. Codex differs: the official Codex manual documents cached login data in `~/.codex/auth.json` or an OS credential store, and the OpenAI Codex repository documents a local app-server JSON-RPC API with `account/read` and `account/rateLimits/read`.

## Selected Approach

Use Codex app-server JSON-RPC as the primary data source.

The app will start or connect to `codex app-server` and make JSON-RPC calls:

- `account/read` for account type, email, and plan information.
- `account/rateLimits/read` for live Codex subscription quota state.

This is preferred over parsing session logs because it can retrieve live quota data without waiting for a recent Codex turn. It is preferred over automating `/status` because terminal scraping is brittle on Windows.

The app-server surface is documented by OpenAI's Codex repository, but parts of it are experimental. The implementation must keep the protocol client small and isolated so future protocol changes only affect one module.

## Architecture

Create a new package and executable:

- `usage_monitor_for_codex/`
- `usage_monitor_for_codex.spec`
- `UsageMonitorForCodex.exe`
- `codex-usage-monitor-settings.json`

The package should copy the proven structure of `usage_monitor_for_claude`, with Codex-specific names and constants.

Core modules:

- `codex_cli.py`: discover `codex.cmd` or `codex.exe`, avoid PowerShell `.ps1` shims, run `codex --version`, and expose project/documentation URLs.
- `codex_rpc.py`: start the Codex app-server subprocess, perform JSON-RPC initialization, call `account/read` and `account/rateLimits/read`, parse responses, and normalize data for the rest of the app.
- `cache.py`: keep the current cache pattern, but cache normalized Codex usage and account data.
- `app.py`, `tray_icon.py`, `popup.py`, `settings.py`, `formatting.py`, `autostart.py`, `command.py`, `idle.py`, `single_instance.py`, and `i18n.py`: reuse the Claude app patterns with Codex naming and text.

## Data Mapping

Normalize the app-server response into the same broad shape the current tray and popup already understand.

Codex rate-limit fields:

- `rateLimits.primary.usedPercent` -> `five_hour.utilization`
- `rateLimits.primary.resetsAt` -> `five_hour.resets_at`
- `rateLimits.primary.windowDurationMins` -> five-hour period length
- `rateLimits.secondary.usedPercent` -> `seven_day.utilization`
- `rateLimits.secondary.resetsAt` -> `seven_day.resets_at`
- `rateLimits.secondary.windowDurationMins` -> weekly period length
- `rateLimits.planType` -> account plan
- `rateLimits.credits` -> optional credits section
- `rateLimits.rateLimitReachedType` -> optional blocked/limited status

If `rateLimitsByLimitId.codex` is present, prefer it. Otherwise use top-level `rateLimits`.

Convert `resetsAt` Unix timestamps in seconds to ISO 8601 strings so the existing reset countdown and elapsed-period helpers can be reused with minimal changes.

The app should display used percentage, matching the Claude monitor's visual semantics. If Codex presents remaining percentage elsewhere, convert it before display; do not mix remaining and used labels.

## User Experience

The app should behave like the Claude monitor:

- Hovering the tray icon shows a tooltip with five-hour and weekly usage and reset times.
- Left-click opens the detailed popup.
- Right-click opens a context menu with show popup, autostart toggle, test event commands, restart, project/docs link, and quit.
- The tray icon displays two progress bars by default: five-hour and weekly.
- Threshold and reset notifications continue to work for both normalized quota windows.
- Idle/lock pause behavior remains unchanged.

The popup should show:

- Account email when `account/read` returns it.
- Plan type from account or rate-limit data.
- Five-hour and weekly Codex quota bars.
- Credits/balance only when the Codex response includes useful credit data.
- Installed Codex CLI version.
- A clear status message when Codex is missing, not logged in, or the app-server cannot return rate limits.

## Failure Handling

Expected failures:

- Codex CLI is not installed.
- Only `codex.ps1` is discoverable and cannot run under current PowerShell execution policy.
- User is not logged in to Codex.
- Codex is configured to use API-key auth, where subscription quota data may not apply.
- App-server startup fails or returns an incompatible response shape.
- Network/auth refresh errors are surfaced by app-server.

For these failures, the tray should show a `!` status icon and the popup should show concise actionable text. The app should not ask the user to paste tokens. It should not read or log raw Codex tokens.

## Security Boundary

The Codex protocol client is the only module that may interact with Codex authentication-derived data. It must not log tokens, dump raw auth files, or transmit data to any service other than the local Codex app-server process and whatever Codex itself contacts.

The app should prefer app-server auth handling over direct `~/.codex/auth.json` reads because Codex may store credentials in the OS keyring. Direct auth-file reads are out of scope for v1 unless the app-server path proves unusable and the user explicitly approves a fallback.

## Packaging

The PyInstaller build should produce a separate executable named `UsageMonitorForCodex.exe`. The existing Claude executable, package, icon, and spec should remain untouched unless shared build helpers are introduced with clear names.

The Codex build should include:

- Codex package files.
- Popup HTML/CSS/JS assets.
- Locale JSON files.
- A Codex-specific icon if available; otherwise a temporary adapted icon is acceptable for the first implementation pass.

## Documentation

Update or add docs for:

- Quick start for `UsageMonitorForCodex.exe`.
- Codex login requirement.
- App-server/internal protocol caveat.
- Difference between subscription quota monitoring and API billing usage.
- Settings filename and location.
- Build instructions.

The README should not claim official OpenAI support.

## Testing

Add focused unit tests for:

- Codex CLI discovery, including `.ps1` shim avoidance and `.cmd` preference.
- JSON-RPC response parsing and normalization.
- Unix timestamp conversion to ISO reset times.
- Handling absent `secondary`, absent credits, and `rateLimitsByLimitId.codex`.
- Cache state transitions on success and app-server errors.
- Popup snapshot mapping for email, plan, usage bars, credits, and status.
- Tooltip formatting using normalized Codex data.

Manual smoke test:

1. Run from source with `python -m usage_monitor_for_codex`.
2. Confirm tray icon appears.
3. Confirm tooltip shows Codex five-hour and weekly usage.
4. Open popup and verify account, plan, reset times, and installed Codex version.
5. Build with PyInstaller and repeat the smoke test against `dist/UsageMonitorForCodex.exe`.

## Resolved Decisions

No app-server fallback is included in v1 beyond showing a clear error. Log parsing can be added later if app-server startup is too slow or unreliable.

The first implementation can keep the existing visual style and interaction model. Branding refinements are secondary to correct usage data and packaging separation.

## Sources

- Official Codex manual fetched 2026-06-08: `https://developers.openai.com/codex/codex-manual.md`
- OpenAI Codex app-server README: `https://github.com/openai/codex/blob/main/codex-rs/app-server/README.md`
- OpenAI Codex MCP interface docs: `https://github.com/openai/codex/blob/main/codex-rs/docs/codex_mcp_interface.md`
- OpenAI Codex issue documenting verified `account/rateLimits/read` shape: `https://github.com/openai/codex/issues/24080`
