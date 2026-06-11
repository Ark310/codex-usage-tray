"""
Codex CLI Tests
================

Unit tests for Codex CLI discovery and version parsing.
"""
from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from usage_monitor_for_codex import codex_cli
from usage_monitor_for_codex.codex_cli import cli_version, login_command, login_status


class TestDiscoverCliPath(unittest.TestCase):
    """Tests for _discover_cli_path()."""

    @patch('usage_monitor_for_codex.codex_cli.shutil.which')
    def test_uses_which_when_cmd_found(self, mock_which):
        with TemporaryDirectory() as tmp:
            fake = Path(tmp) / 'codex.cmd'
            fake.touch()
            mock_which.return_value = str(fake)
            self.assertEqual(codex_cli._discover_cli_path(), fake)

    @patch('usage_monitor_for_codex.codex_cli.shutil.which')
    def test_substitutes_cmd_for_ps1(self, mock_which):
        with TemporaryDirectory() as tmp:
            ps1 = Path(tmp) / 'codex.ps1'
            cmd = Path(tmp) / 'codex.cmd'
            ps1.touch()
            cmd.touch()
            mock_which.return_value = str(ps1)
            self.assertEqual(codex_cli._discover_cli_path(), cmd)

    @patch('usage_monitor_for_codex.codex_cli.shutil.which')
    def test_substitutes_exe_for_ps1_when_no_cmd(self, mock_which):
        with TemporaryDirectory() as tmp:
            ps1 = Path(tmp) / 'codex.ps1'
            exe = Path(tmp) / 'codex.exe'
            ps1.touch()
            exe.touch()
            mock_which.return_value = str(ps1)
            self.assertEqual(codex_cli._discover_cli_path(), exe)

    @patch('usage_monitor_for_codex.codex_cli.shutil.which', return_value=None)
    def test_falls_back_to_appdata_npm_codex_cmd(self, _mock_which):
        with TemporaryDirectory() as tmp:
            npm_dir = Path(tmp) / 'npm'
            npm_dir.mkdir()
            cmd = npm_dir / 'codex.cmd'
            cmd.touch()
            with patch.dict(os.environ, {'APPDATA': str(tmp)}, clear=False):
                self.assertEqual(codex_cli._discover_cli_path(), cmd)

    @patch('usage_monitor_for_codex.codex_cli.shutil.which', return_value=None)
    def test_last_resort_returns_user_local_codex_exe(self, _mock_which):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            with patch('usage_monitor_for_codex.codex_cli.Path.home', return_value=home), \
                 patch.dict(os.environ, {'APPDATA': str(tmp)}, clear=False):
                result = codex_cli._discover_cli_path()
        self.assertEqual(result, home / '.local' / 'bin' / 'codex.exe')


class TestCliVersion(unittest.TestCase):
    """Tests for cli_version()."""

    def setUp(self):
        codex_cli._version_cache.clear()

    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    @patch('pathlib.Path.stat', return_value=MagicMock(st_mtime=1000.0))
    def test_parses_bare_version(self, _mock_stat, mock_run):
        mock_run.return_value = MagicMock(stdout='1.2.3\n', returncode=0)
        self.assertEqual(cli_version(Path('/fake/codex.exe')), '1.2.3')

    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    @patch('pathlib.Path.stat', return_value=MagicMock(st_mtime=1000.0))
    def test_parses_codex_cli_prefixed_version(self, _mock_stat, mock_run):
        mock_run.return_value = MagicMock(stdout='codex-cli 1.2.3\n', returncode=0)
        self.assertEqual(cli_version(Path('/fake/codex.exe')), '1.2.3')

    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    @patch('pathlib.Path.stat', return_value=MagicMock(st_mtime=1000.0))
    def test_returns_empty_for_non_version_output(self, _mock_stat, mock_run):
        mock_run.return_value = MagicMock(stdout='not a version\n', returncode=1)
        self.assertEqual(cli_version(Path('/fake/codex.exe')), '')

    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    @patch('pathlib.Path.stat', return_value=MagicMock(st_mtime=1000.0))
    def test_timeout_returns_empty(self, _mock_stat, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(cmd='codex', timeout=10)
        self.assertEqual(cli_version(Path('/fake/codex.exe')), '')

    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    @patch('pathlib.Path.stat', return_value=MagicMock(st_mtime=1000.0))
    def test_calls_subprocess_without_shell(self, _mock_stat, mock_run):
        mock_run.return_value = MagicMock(stdout='1.2.3\n', returncode=0)
        path = Path('/fake/codex.exe')
        cli_version(path)
        mock_run.assert_called_once_with(
            [str(path), '--version'],
            capture_output=True, text=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )


class TestLoginStatus(unittest.TestCase):
    """Tests for Codex login diagnostics."""

    @patch('pathlib.Path.is_file', return_value=True)
    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    def test_login_status_logged_in(self, mock_run, _mock_is_file):
        mock_run.return_value = MagicMock(stdout='Logged in as user@example.com\n', stderr='', returncode=0)
        path = Path('/fake/codex.cmd')

        result = login_status(path)

        self.assertEqual(result['state'], 'logged_in')
        self.assertIn('user@example.com', result['message'])
        mock_run.assert_called_once_with(
            [str(path), 'login', 'status'],
            capture_output=True, text=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )

    @patch('pathlib.Path.is_file', return_value=True)
    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    def test_login_status_not_logged_in(self, mock_run, _mock_is_file):
        mock_run.return_value = MagicMock(stdout='Not logged in\n', stderr='', returncode=1)
        path = Path('/fake/codex.cmd')

        result = login_status(path)

        self.assertEqual(result['state'], 'not_logged_in')
        self.assertEqual(result['command'], login_command(path))

    @patch('pathlib.Path.is_file', return_value=True)
    @patch('usage_monitor_for_codex.codex_cli.subprocess.run')
    def test_login_status_command_failure(self, mock_run, _mock_is_file):
        mock_run.return_value = MagicMock(stdout='', stderr='boom\n', returncode=2)
        path = Path('/fake/codex.cmd')

        result = login_status(path)

        self.assertEqual(result['state'], 'error')
        self.assertIn('boom', result['message'])

    def test_login_status_missing_cli(self):
        path = Path('/missing/codex.cmd')
        result = login_status(path)

        self.assertEqual(result['state'], 'missing')
        self.assertEqual(result['command'], login_command(path))

    def test_login_command_quotes_spaced_paths(self):
        self.assertEqual(
            login_command(Path('C:/Program Files/Codex/codex.cmd')),
            '"C:\\Program Files\\Codex\\codex.cmd" login',
        )


if __name__ == '__main__':
    unittest.main()
