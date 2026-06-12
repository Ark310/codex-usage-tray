# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller onedir spec file for Usage Monitor for Codex.

This is the default Codex build because Windows Defender repeatedly removes
the self-extracting one-file PyInstaller executable on this machine.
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
        'numpy', 'numpy_distutils',
        'yaml',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

# Some Defender configurations scan PyInstaller's bootloader during Windows
# resource updates and fail with WinError 225. Avoid resource stamping for the
# portable build; the app does not require a custom icon/version resource.
if sys.platform == 'win32':
    from PyInstaller.utils.win32 import winmanifest, winutils

    winmanifest.write_manifest_to_executable = lambda build_name, manifest: None
    winutils.set_exe_build_timestamp = lambda exe_path, timestamp: None
    winutils.update_exe_pe_checksum = lambda exe_path: None

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='UsageMonitorForCodex',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    contents_directory='.',
    icon='NONE',
    version=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='UsageMonitorForCodex',
)
