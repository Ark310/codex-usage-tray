# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Usage Monitor for Codex.

Build:
  pyinstaller usage_monitor_for_codex.spec
"""

import sys

a = Analysis(
    ['usage_monitor_for_codex/__main__.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('locale/*.json', 'locale'),
        ('usage_monitor_for_codex/popup/popup.html', 'usage_monitor_for_codex/popup'),
        ('usage_monitor_for_codex/popup/popup.css', 'usage_monitor_for_codex/popup'),
        ('usage_monitor_for_codex/popup/popup.js', 'usage_monitor_for_codex/popup'),
    ],
    hiddenimports=[
        'pystray._win32',
        'pystray._util',
        'pystray._util.win32',
        'webview',
        'webview.platforms.edgechromium',
        'clr_loader',
        'pythonnet',
        'bottle',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'unittest', 'test',
        'xmlrpc', 'pydoc',
        'tkinter', '_tkinter',
        'PIL._avif', 'PIL._webp',
        'PIL._imagingcms', 'PIL._imagingmath', 'PIL._imagingtk', 'PIL._imagingmorph',
        'setuptools', '_distutils_hack',
        'asyncio', 'concurrent',
        'multiprocessing',
        'xml', 'tomllib',
        'sqlite3',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

# Some Windows Defender configurations block PyInstaller's manifest embedding
# step with WinError 225 even after icons and version resources are disabled.
# The app does not rely on a custom manifest, so skip that write for this build.
if sys.platform == 'win32':
    from PyInstaller.utils.win32 import winmanifest, winutils

    winmanifest.write_manifest_to_executable = lambda build_name, manifest: None
    winutils.set_exe_build_timestamp = lambda exe_path, timestamp: None
    winutils.update_exe_pe_checksum = lambda exe_path: None

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='UsageMonitorForCodex',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    icon='NONE',
    version=None,
)
