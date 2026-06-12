"""
cx_Freeze build for Usage Monitor for Codex.

Produces a portable folder:
    dist/UsageMonitorForCodex/UsageMonitorForCodex.exe
"""
from __future__ import annotations

from cx_Freeze import Executable, setup

build_exe_options = {
    'packages': [
        'usage_monitor_for_codex',
        'pystray',
        'webview',
        'PIL',
        'bottle',
        'clr_loader',
        'pythonnet',
    ],
    'include_files': [
        ('locale', 'lib/locale'),
        ('usage_monitor_for_codex/popup', 'lib/usage_monitor_for_codex/popup'),
    ],
    'excludes': [
        'tkinter',
        'unittest',
        'test',
        'xmlrpc',
        'pydoc',
        'sqlite3',
        'numpy',
        'pandas',
        'scipy',
        'matplotlib',
        'IPython',
        'jupyter',
        'notebook',
        'yaml',
        'PyInstaller',
        'pyinstaller_hooks_contrib',
        'altgraph',
        'pefile',
        'win32ctypes',
        'setuptools',
        'wheel',
    ],
    'include_msvcr': True,
}


def main() -> None:
    """Run the cx_Freeze setup."""
    setup(
        name='UsageMonitorForCodex',
        version='0.1.0',
        description='Windows tray monitor for Codex subscription usage',
        options={'build_exe': build_exe_options},
        executables=[
            Executable(
                'usage_monitor_for_codex/__main__.py',
                target_name='UsageMonitorForCodex.exe',
                base='Win32GUI',
            ),
        ],
    )


if __name__ == '__main__':
    main()
