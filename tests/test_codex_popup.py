"""
Codex Popup Tests
=================

Focused tests for Codex-specific popup data.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from usage_monitor_for_codex.cache import CacheSnapshot
from usage_monitor_for_codex.popup import _snapshot_to_dict


def _snap(usage=None, profile=None, last_success_time=None, refreshing=False, last_error=None, version=1) -> CacheSnapshot:
    return CacheSnapshot(
        usage=usage or {},
        profile=profile,
        last_success_time=last_success_time,
        refreshing=refreshing,
        last_error=last_error,
        version=version,
    )


class TestCodexPopupStatusActions(unittest.TestCase):
    """Tests for Codex-specific status action data."""

    @patch('usage_monitor_for_codex.popup._codex_installations', return_value=[])
    def test_login_required_status_includes_action(self, _mock_installations):
        usage = {
            'error': 'Codex is not logged in. Run codex.cmd login first.',
            'error_code': 'login_required',
            'action': 'login',
            'command': 'C:\\Users\\Me\\AppData\\Roaming\\npm\\codex.cmd login',
        }

        result = _snapshot_to_dict(_snap(usage=usage, last_error=usage['error']), installations=[])

        self.assertEqual(result['status']['text'], 'Codex is not logged in. Run codex.cmd login first.')
        self.assertTrue(result['status']['is_error'])
        self.assertEqual(result['status']['action'], 'login')
        self.assertEqual(result['status']['action_label'], 'Open Codex Login')
        self.assertEqual(result['status']['command'], 'C:\\Users\\Me\\AppData\\Roaming\\npm\\codex.cmd login')

    @patch('usage_monitor_for_codex.popup._codex_installations', return_value=[])
    def test_generic_error_has_no_login_action(self, _mock_installations):
        usage = {'error': 'Codex app-server unavailable', 'error_code': 'app_server_error'}

        result = _snapshot_to_dict(_snap(usage=usage, last_error=usage['error']), installations=[])

        self.assertNotIn('action', result['status'])


if __name__ == '__main__':
    unittest.main()
