# Codex Usage Tray

*Repository `codex-usage-tray`. Inside the code and build scripts the app keeps its original name, **Usage Monitor for Codex**.*

> 🍴 **Fork of [jens-duttke/usage-monitor-for-claude](https://github.com/jens-duttke/usage-monitor-for-claude) by Jens Duttke (MIT).** Forked at upstream `8cfac62` (v1.15.1, 2026-05-17). Upstream history and authorship are preserved, and the original Claude app is still in this tree, unchanged.

> A Windows tray app that shows your **OpenAI Codex subscription limits** (five-hour and weekly windows, reset times, plan and credits) using the same lightweight tray icon and popup as Usage Monitor for Claude. It reads live quota over Codex's local `app-server` JSON-RPC interface.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![pystray](https://img.shields.io/badge/tray-pystray-informational)
![pywebview](https://img.shields.io/badge/popup-pywebview-informational)
![Codex](https://img.shields.io/badge/data-codex%20app--server%20JSON--RPC-412991?logo=openai)
![cx_Freeze](https://img.shields.io/badge/build-cx__Freeze%20%7C%20PyInstaller-yellow)
![Tests](https://img.shields.io/badge/tests-791%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Built with Codex](https://img.shields.io/badge/Built%20with-Codex-412991?logo=openai)

<!-- showcase:banner:start -->
> 🧭 Part of **Abdul Raqeeb Khatri's portfolio**: [📂 Hub](https://github.com/Ark310/portfolio) · [🌐 Site](https://portfolio.khatris.ca) · [💼 Experience](https://github.com/Ark310/experience)
<!-- showcase:banner:end -->

## Overview

I relied on the upstream *Usage Monitor for Claude* tray app to keep an eye on Claude limits, and wanted the same glanceable tray icon for **Codex**. The Claude app gets its numbers from Anthropic's OAuth usage endpoint. Codex has no equivalent public endpoint, but the Codex CLI ships a local JSON-RPC server (`codex app-server --stdio`) that exposes `account/read` and `account/rateLimits/read`.

This fork adds a **separate app**, `usage_monitor_for_codex`, built on the proven upstream structure (tray icon, popup, settings, event commands, autostart, single-instance lock) and swaps the data layer for an isolated app-server client. It also handles the real-world failures that sank the first build: a PowerShell execution-policy-blocked `codex.ps1` shim, logged-out CLIs, antivirus quarantines of one-file executables, and a console window that wouldn't go away.

> Not affiliated with OpenAI. This is also a different project from [hybrid2102/usage-monitor-for-codex](https://github.com/hybrid2102/usage-monitor-for-codex), which upstream later listed as a related project.

<!-- showcase:why-impact:start -->
## 💡 Why I Built It

The Claude tray monitor made limits glanceable, but Codex had no equivalent and no public usage endpoint.

## 📈 Impact

- A glanceable tray icon for Codex limits, fed by the CLI's local JSON-RPC server instead of stale logs or brittle scraping.
- Handles the real-world failures that sank the first build: blocked PowerShell shims, logged-out CLIs and antivirus quarantines.
- 43 new tests cover the RPC client, CLI checks, popup and build targets.

`43 new tests` · `791 tests total`
<!-- showcase:why-impact:end -->

## Features

- **Five-hour and weekly Codex usage** as two bars in the tray icon, with reset countdowns, account email, plan and optional credit balance in the popup.
- **Isolated protocol client**: all Codex wire details live in `codex_rpc.py` (~350 lines). It initializes the app-server, runs requests over stdio, and normalizes rate-limit windows and the account payload, so protocol changes stay contained.
- **One-click diagnostics**: on start and refresh the app checks *CLI installed → runnable executable → logged in → rate limits available*. Any failure shows an error marker in the tray and an actionable message in the popup instead of a crash.
- **Open Codex Login** button that launches `codex login` in a terminal when the session is missing or expired.
- **Shim-proof CLI resolution**: prefers `codex.cmd` / `codex.exe` over the npm `codex.ps1` shim that the system execution policy blocks.
- **Independent from the Claude app**: its own mutex, autostart registry name, settings file (`codex-usage-monitor-settings.json` next to the exe, in `%CODEX_HOME%` or `~/.codex`) and version resource, so both monitors can run side by side.
- **Portable GUI build by default**: a cx_Freeze folder build that starts with one double-click and no console window. PyInstaller one-file and folder specs remain available for diagnostics.
- Keeps upstream's adaptive polling, idle detection, threshold/reset event commands and 13-language UI.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Tray / popup | pystray + Pillow, pywebview (WebView2) |
| Data | `codex app-server --stdio` JSON-RPC (`account/read`, `account/rateLimits/read`) |
| CLI checks | `codex.cmd login status`, subprocess with hidden windows |
| Packaging | cx_Freeze (default), PyInstaller (`codex-pyinstaller`, `codex-onefile`) via `build.py` |
| Tests | pytest / unittest, 791 tests (upstream suite + Codex modules) |

## Architecture

```
            ┌──────────────── usage_monitor_for_codex ────────────────┐
 codex.cmd ◄┤ codex_cli.py   installed? runnable? logged in?           │
            │ codex_rpc.py ──► codex app-server --stdio (JSON-RPC)     │
            │      account/read · account/rateLimits/read              │
            │ cache.py  ── staged status + normalized windows ──►      │
            │ app.py / tray_icon.py  (two-bar icon, polling, events)   │
            │ popup.py + popup/  (usage, reset times, Open Codex Login)│
            └──────────────────────────────────────────────────────────┘
 usage_monitor_for_claude/   ← upstream app, unchanged
```

## Getting Started

```powershell
git clone https://github.com/Ark310/codex-usage-tray.git
cd codex-usage-tray
python -m venv .venv; .\.venv\Scripts\activate
pip install -r requirements.txt pytest cx_Freeze
codex.cmd login                         # once; the app needs a signed-in Codex CLI
python -m usage_monitor_for_codex       # run from source
python -m pytest                        # 791 tests
python build.py codex                   # → dist\UsageMonitorForCodex\UsageMonitorForCodex.exe
python build.py claude                  # upstream Claude monitor still builds as before
```

Keep the rest of the `dist\UsageMonitorForCodex\` folder next to the exe. Full user notes are in [README-CODEX.md](README-CODEX.md). The upstream Claude monitor's README is kept at [docs/README-usage-monitor-for-claude.md](docs/README-usage-monitor-for-claude.md).

## Configuration

Create `codex-usage-monitor-settings.json` with only the keys you want to override (same schema as upstream's [docs/configuration.md](docs/configuration.md)). It's looked up next to the exe (or the project root from source), then `%CODEX_HOME%`, then `%USERPROFILE%\.codex`. No credentials are read or stored by the app: authentication stays inside the Codex CLI.

## Project Journey

- **2026-06-08 (fork point v1.15.1)**: asked Codex to *"recreate the same thing but for Codex, a separate app exactly like this"*. After a few clarifying questions it wrote a design spec that chose **app-server JSON-RPC** over parsing session logs (stale until the next turn) or scraping `/status` (brittle on Windows).
- **2026-06-09**: implementation plan approved, then the package scaffolded from the Claude app: settings, autostart, single-instance, tray loop, one-file PyInstaller spec.
- **2026-06-11: the first build "failed miserably"** on a real machine. PowerShell resolved `codex` to a blocked `.ps1` shim, and the login check surfaced raw errors instead of guidance. A diagnostic-fallback plan added `codex_cli.py`, staged status in `cache.py`, and the Open Codex Login button. Antivirus then quarantined the one-file exe as "potentially unwanted software".
- **2026-06-12**: moved to a **portable folder build**. The windowed PyInstaller loader hit an *Ordinal Not Found* error and the console variant left a `cmd` window open, so the default became cx_Freeze with the console hidden. `build.py` gained named targets.
- Early history was reconstructed from file modification times (the working copy came from an upstream ZIP download, not a git clone). The upstream commit whose tree matched that download exactly, apart from the files changed here, is the fork point.
- **Removed from this repo:** the prebuilt `UsageMonitorForClaude.exe`, `build/`, `dist/` and `*.egg-info`.

## 🤖 Built with AI

- Built with **OpenAI Codex** in **3 sessions / 16 prompts** (2026-06-08 → 06-12), following a superpowers-style flow: brainstorm → design spec → plan → implementation → a diagnostic-fallback plan after real-machine failures. Packaged as a fork for this portfolio with **Claude Code**.
- **14** port commits on top of upstream plus 2 portfolio-layer commits, all with a `Co-Authored-By: Claude` trailer. Upstream commits keep their original authors.
- **+6,312** lines across 39 files versus the fork point (about 3,750 lines in the Codex package, including code copied from the Claude app).
- Tests: **791 passed** on this tree (Python 3.12), including **43** new tests for the RPC client, CLI checks, popup, console handling and build targets.

## License

MIT, see [LICENSE](LICENSE). Upstream copyright © 2026 Jens Duttke is retained; the Codex port is © 2026 Abdul Raqeeb Khatri under the same licence.

<!-- showcase:footer:start -->
---

<p align="center"><a href="https://github.com/Ark310/portfolio">← Back to the portfolio hub</a> · <a href="https://portfolio.khatris.ca">Interactive site</a> · <a href="https://github.com/Ark310/experience">Experience</a></p>

**Related projects:** [Knowledge Base Assistant](https://github.com/Ark310/knowledge-base-assistant) · [BLNS: Sanctions Screening R&D](https://github.com/Ark310/blns-sanctions-screening-rag) · [Local LLM Setup](https://github.com/Ark310/local-llm-setup)
<!-- showcase:footer:end -->

## Author

**Abdul Raqeeb Khatri** ([@Ark310](https://github.com/Ark310)), Codex port. Original app by **[Jens Duttke](https://github.com/jens-duttke)**.
