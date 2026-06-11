"""
Codex CLI
=========

Discovers the Codex CLI binary on Windows and provides version detection.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

PROJECT_URL = 'https://github.com/openai/codex'
DOCS_URL = 'https://developers.openai.com/codex'

__all__ = ['CODEX_CLI_PATH', 'PROJECT_URL', 'DOCS_URL', 'cli_version', 'launch_login', 'login_command', 'login_status']


def _discover_cli_path() -> Path:
    """Discover the executable Codex CLI path.

    PowerShell may resolve npm shims to ``codex.ps1`` when ``.PS1`` is in
    ``PATHEXT``.  Subprocess cannot execute that directly under restrictive
    execution policies, so prefer sibling ``.cmd`` or ``.exe`` shims.
    """
    found = shutil.which('codex')
    if found:
        path = Path(found)
        if path.suffix.lower() == '.ps1':
            for ext in ('.cmd', '.exe'):
                alt = path.with_suffix(ext)
                if alt.is_file():
                    return alt
        return path

    appdata = os.environ.get('APPDATA')
    if appdata:
        for name in ('codex.cmd', 'codex.exe'):
            candidate = Path(appdata) / 'npm' / name
            if candidate.is_file():
                return candidate

    return Path.home() / '.local' / 'bin' / 'codex.exe'


CODEX_CLI_PATH = _discover_cli_path()

_version_cache: dict[Path, tuple[float, str]] = {}


def cli_version(path: Path = CODEX_CLI_PATH) -> str:
    """Run ``codex --version`` and return a semantic version string."""
    try:
        mtime = path.stat().st_mtime
        cached = _version_cache.get(path)
        if cached and cached[0] == mtime:
            return cached[1]

        proc = subprocess.run(
            [str(path), '--version'],
            capture_output=True, text=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        text = proc.stdout.strip()
        match = re.search(r'(\d+\.\d+\.\d+)', text)
        version = match.group(1) if match else ''
        _version_cache[path] = (mtime, version)
        return version
    except Exception:
        return ''


def login_command(path: Path = CODEX_CLI_PATH) -> str:
    """Return the command a user can run to start Codex login."""
    path_text = str(path)
    if ' ' in path_text:
        path_text = f'"{path_text}"'
    return f'{path_text} login'


def login_status(path: Path = CODEX_CLI_PATH) -> dict[str, str]:
    """Return a small diagnostic record for ``codex login status``."""
    command = login_command(path)
    if not path.is_file():
        return {
            'state': 'missing',
            'message': 'Codex CLI not found',
            'command': command,
        }

    try:
        proc = subprocess.run(
            [str(path), 'login', 'status'],
            capture_output=True, text=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        return {
            'state': 'error',
            'message': 'Timed out while checking Codex login status',
            'command': command,
        }
    except Exception as exc:
        return {
            'state': 'error',
            'message': str(exc)[:200] or 'Could not check Codex login status',
            'command': command,
        }

    output = (proc.stdout or proc.stderr or '').strip()
    lower = output.lower()
    if proc.returncode == 0 and 'not logged in' not in lower:
        return {
            'state': 'logged_in',
            'message': output or 'Codex is logged in',
            'command': command,
        }
    if 'not logged in' in lower:
        return {
            'state': 'not_logged_in',
            'message': output or 'Not logged in',
            'command': command,
        }
    return {
        'state': 'error',
        'message': output or f'Codex login status failed with exit code {proc.returncode}',
        'command': command,
    }


def launch_login(path: Path = CODEX_CLI_PATH) -> bool:
    """Open Codex login in a new console window."""
    if not path.is_file():
        return False
    try:
        subprocess.Popen([str(path), 'login'], creationflags=subprocess.CREATE_NEW_CONSOLE)
        return True
    except Exception:
        return False
