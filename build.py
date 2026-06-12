"""
Build Script
=============

Builds standalone EXEs for the usage monitor apps.

Usage:
    python build.py
    python build.py claude
    python build.py codex
    python build.py codex-pyinstaller
    python build.py codex-onefile

Produces:
    dist/UsageMonitorForClaude.exe
    dist/UsageMonitorForCodex/UsageMonitorForCodex.exe
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent
DIST = ROOT / 'dist'
TARGETS = {
    'claude': {
        'spec': ROOT / 'usage_monitor_for_claude.spec',
        'exe': DIST / 'UsageMonitorForClaude.exe',
    },
    'codex': {
        'setup': ROOT / 'setup_cx_freeze_codex.py',
        'exe': DIST / 'UsageMonitorForCodex' / 'UsageMonitorForCodex.exe',
    },
    'codex-pyinstaller': {
        'spec': ROOT / 'usage_monitor_for_codex_portable.spec',
        'exe': DIST / 'UsageMonitorForCodex' / 'UsageMonitorForCodex.exe',
    },
    'codex-onefile': {
        'spec': ROOT / 'usage_monitor_for_codex.spec',
        'exe': DIST / 'UsageMonitorForCodex.exe',
    },
}


def build(target: str = 'claude') -> None:
    """Run PyInstaller to produce the standalone EXE."""
    if target not in TARGETS:
        valid = ', '.join(sorted(TARGETS))
        print(f'Unknown build target: {target}. Valid targets: {valid}')
        sys.exit(2)

    config: dict[str, Any] = TARGETS[target]
    exe = config['exe']
    if 'setup' in config:
        print(f'Starting cx_Freeze build for {target} ...')
        _clean_dist_dir(exe.parent)
        cmd = [
            sys.executable,
            str(config['setup']),
            'build_exe',
            '--build-exe',
            str(exe.parent),
        ]
    else:
        print(f'Starting PyInstaller build for {target} ...')
        cmd = [sys.executable, '-m', 'PyInstaller', '--clean', '--noconfirm', str(config['spec'])]
    subprocess.check_call(cmd, cwd=str(ROOT))

    if exe.exists():
        size_mb = exe.stat().st_size / (1024 * 1024)
        print(f'\nBuild successful!  {exe}  ({size_mb:.1f} MB)')
    else:
        print('\nBuild failed - EXE not found.')
        sys.exit(1)


def _clean_dist_dir(path: Path) -> None:
    """Remove a previous cx_Freeze output directory under dist."""
    resolved = path.resolve()
    dist_root = DIST.resolve()
    if resolved == dist_root or dist_root not in resolved.parents:
        raise RuntimeError(f'Refusing to clean path outside dist: {resolved}')
    if resolved.exists():
        shutil.rmtree(resolved)


if __name__ == '__main__':
    build(sys.argv[1].lower() if len(sys.argv) > 1 else 'claude')
