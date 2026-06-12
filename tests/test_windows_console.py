"""
Windows Console Tests
=====================

Unit tests for frozen-build console window handling.
"""
from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from usage_monitor_for_codex.windows_console import hide_console_window


class TestHideConsoleWindow(unittest.TestCase):
    """Tests for hide_console_window()."""

    def test_does_nothing_for_verbose_mode(self):
        fake_ctypes = SimpleNamespace(
            windll=SimpleNamespace(
                kernel32=SimpleNamespace(GetConsoleWindow=MagicMock(return_value=123)),
                user32=SimpleNamespace(ShowWindow=MagicMock()),
            ),
        )

        with patch('usage_monitor_for_codex.windows_console.ctypes', fake_ctypes):
            hide_console_window(verbose=True, frozen=True)

        fake_ctypes.windll.user32.ShowWindow.assert_not_called()

    def test_does_nothing_when_not_frozen(self):
        fake_ctypes = SimpleNamespace(
            windll=SimpleNamespace(
                kernel32=SimpleNamespace(GetConsoleWindow=MagicMock(return_value=123)),
                user32=SimpleNamespace(ShowWindow=MagicMock()),
            ),
        )

        with patch('usage_monitor_for_codex.windows_console.ctypes', fake_ctypes):
            hide_console_window(verbose=False, frozen=False)

        fake_ctypes.windll.user32.ShowWindow.assert_not_called()

    def test_hides_console_for_non_verbose_frozen_app(self):
        fake_ctypes = SimpleNamespace(
            windll=SimpleNamespace(
                kernel32=SimpleNamespace(GetConsoleWindow=MagicMock(return_value=123)),
                user32=SimpleNamespace(ShowWindow=MagicMock()),
            ),
        )

        with patch('usage_monitor_for_codex.windows_console.ctypes', fake_ctypes):
            hide_console_window(verbose=False, frozen=True)

        fake_ctypes.windll.user32.ShowWindow.assert_called_once_with(123, 0)


if __name__ == '__main__':
    unittest.main()
