"""
Windows Console
===============

Small helpers for frozen console-window handling.
"""
from __future__ import annotations

import ctypes
import sys

__all__ = ['hide_console_window']

_SW_HIDE = 0


def hide_console_window(*, verbose: bool, frozen: bool | None = None) -> None:
    """Hide the console attached by the frozen launcher in normal mode.

    Parameters
    ----------
    verbose : bool
        Whether startup diagnostics should keep the console visible.
    frozen : bool or None
        Frozen-build state.  If None, read from ``sys.frozen``.
    """
    if verbose:
        return
    if frozen is None:
        frozen = bool(getattr(sys, 'frozen', False))
    if not frozen:
        return

    console_hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if console_hwnd:
        ctypes.windll.user32.ShowWindow(console_hwnd, _SW_HIDE)
