"""
Codex RPC Tests
================

Unit tests for Codex app-server response normalization.
"""
from __future__ import annotations

import unittest
import json
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from usage_monitor_for_codex.codex_rpc import CodexAppServerClient, fetch_profile, fetch_usage, normalize_account, normalize_rate_limits


def _ts(iso: str) -> int:
    return int(datetime.fromisoformat(iso).timestamp())


class TestNormalizeRateLimits(unittest.TestCase):
    """Tests for normalize_rate_limits()."""

    def test_prefers_rate_limits_by_limit_id_codex(self):
        payload = {
            'rateLimits': {
                'primary': {'usedPercent': 99, 'resetsAt': _ts('2026-06-09T20:00:00+00:00')},
            },
            'rateLimitsByLimitId': {
                'codex': {
                    'primary': {'usedPercent': 12, 'resetsAt': _ts('2026-06-09T21:00:00+00:00')},
                    'secondary': {'usedPercent': 34, 'resetsAt': _ts('2026-06-16T21:00:00+00:00')},
                    'planType': 'plus',
                },
            },
        }

        result = normalize_rate_limits(payload)

        self.assertEqual(result['five_hour']['utilization'], 12.0)
        self.assertEqual(result['seven_day']['utilization'], 34.0)
        self.assertEqual(result['plan_type'], 'plus')

    def test_maps_top_level_primary_and_secondary(self):
        payload = {
            'rateLimits': {
                'primary': {
                    'usedPercent': 42.5,
                    'resetsAt': _ts('2026-06-09T20:00:00+00:00'),
                    'windowDurationMins': 300,
                },
                'secondary': {
                    'usedPercent': 88,
                    'resetsAt': _ts('2026-06-16T20:00:00+00:00'),
                    'windowDurationMins': 10080,
                },
            },
        }

        result = normalize_rate_limits(payload)

        self.assertEqual(result['five_hour']['utilization'], 42.5)
        self.assertEqual(result['five_hour']['resets_at'], '2026-06-09T20:00:00+00:00')
        self.assertEqual(result['five_hour']['period_seconds'], 18000)
        self.assertEqual(result['seven_day']['utilization'], 88.0)
        self.assertEqual(result['seven_day']['resets_at'], '2026-06-16T20:00:00+00:00')
        self.assertEqual(result['seven_day']['period_seconds'], 604800)

    def test_missing_secondary_is_allowed(self):
        payload = {
            'rateLimits': {
                'primary': {'usedPercent': 42, 'resetsAt': _ts('2026-06-09T20:00:00+00:00')},
            },
        }

        result = normalize_rate_limits(payload)

        self.assertIn('five_hour', result)
        self.assertNotIn('seven_day', result)

    def test_credits_are_normalized_as_extra_usage(self):
        payload = {
            'rateLimits': {
                'primary': {'usedPercent': 10, 'resetsAt': _ts('2026-06-09T20:00:00+00:00')},
                'credits': {'balance': 250, 'granted': 1000},
            },
        }

        result = normalize_rate_limits(payload)

        self.assertEqual(result['extra_usage'], {
            'is_enabled': True,
            'used_credits': 750.0,
            'monthly_limit': 1000.0,
        })

    def test_individual_limit_is_normalized_as_extra_usage(self):
        payload = {
            'rateLimits': {
                'primary': {'usedPercent': 10, 'resetsAt': _ts('2026-06-09T20:00:00+00:00')},
                'individualLimit': {'used': 200, 'limit': 1000},
            },
        }

        result = normalize_rate_limits(payload)

        self.assertEqual(result['extra_usage'], {
            'is_enabled': True,
            'used_credits': 200.0,
            'monthly_limit': 1000.0,
        })

    def test_empty_payload_returns_error(self):
        self.assertEqual(normalize_rate_limits({}), {'error': 'Codex rate limits unavailable'})

    def test_invalid_timestamp_omits_reset(self):
        payload = {'rateLimits': {'primary': {'usedPercent': 10, 'resetsAt': 'bad'}}}

        result = normalize_rate_limits(payload)

        self.assertEqual(result['five_hour']['utilization'], 10.0)
        self.assertEqual(result['five_hour']['resets_at'], '')


class TestNormalizeAccount(unittest.TestCase):
    """Tests for normalize_account()."""

    def test_normalizes_account_email_and_plan(self):
        payload = {
            'account': {'email': 'user@example.com', 'planType': 'pro'},
        }

        result = normalize_account(payload)

        self.assertEqual(result, {
            'account': {'email': 'user@example.com', 'uuid': ''},
            'organization': {'organization_type': 'pro'},
        })

    def test_none_account_returns_none(self):
        self.assertIsNone(normalize_account(None))


class FakeProcess:
    """Small fake Popen result for JSONL app-server tests."""

    def __init__(self, responses: list[dict]):
        self.stdin = StringIO()
        self.stdout = StringIO(''.join(json.dumps(r) + '\n' for r in responses))
        self.stderr = StringIO()
        self.returncode = None
        self.terminated = False

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        self.returncode = 0

    def kill(self):
        self.returncode = -9


class TestCodexAppServerClient(unittest.TestCase):
    """Tests for the JSON-RPC app-server client."""

    def test_initializes_then_sends_account_requests(self):
        process = FakeProcess([
            {'id': 1, 'result': {'userAgent': 'codex-test'}},
            {'id': 2, 'result': {'account': {'email': 'user@example.com', 'planType': 'plus'}}},
            {'id': 3, 'result': {'rateLimits': {'primary': {'usedPercent': 25, 'resetsAt': _ts('2026-06-09T20:00:00+00:00')}}}},
        ])
        client = CodexAppServerClient(Path('/fake/codex.cmd'), process_factory=lambda *a, **k: process)

        account, usage = client.fetch_account_and_usage()

        sent = [json.loads(line) for line in process.stdin.getvalue().splitlines()]
        self.assertEqual(sent[0]['method'], 'initialize')
        self.assertEqual(sent[1]['method'], 'initialized')
        self.assertEqual(sent[2]['method'], 'account/read')
        self.assertEqual(sent[3]['method'], 'account/rateLimits/read')
        self.assertEqual(account['account']['email'], 'user@example.com')
        self.assertEqual(usage['five_hour']['utilization'], 25.0)

    def test_json_rpc_error_becomes_runtime_error(self):
        process = FakeProcess([
            {'id': 1, 'result': {}},
            {'id': 2, 'error': {'message': 'not logged in'}},
        ])
        client = CodexAppServerClient(Path('/fake/codex.cmd'), process_factory=lambda *a, **k: process)

        with self.assertRaisesRegex(RuntimeError, 'not logged in'):
            client.fetch_profile()

    @patch('usage_monitor_for_codex.codex_rpc.CODEX_CLI_PATH')
    def test_fetch_usage_reports_missing_cli(self, mock_path):
        mock_path.is_file.return_value = False

        result = fetch_usage()

        self.assertEqual(result['error_code'], 'codex_missing')
        self.assertEqual(result['action'], 'install')
        self.assertIn('Codex CLI not found', result['error'])

    @patch('usage_monitor_for_codex.codex_rpc.login_status')
    @patch('usage_monitor_for_codex.codex_rpc.CODEX_CLI_PATH')
    def test_fetch_usage_reports_login_required_before_app_server(self, mock_path, mock_login_status):
        mock_path.is_file.return_value = True
        mock_login_status.return_value = {
            'state': 'not_logged_in',
            'message': 'Not logged in',
            'command': 'C:\\Users\\Me\\AppData\\Roaming\\npm\\codex.cmd login',
        }

        result = fetch_usage()

        self.assertEqual(result['error_code'], 'login_required')
        self.assertEqual(result['action'], 'login')
        self.assertEqual(result['command'], 'C:\\Users\\Me\\AppData\\Roaming\\npm\\codex.cmd login')
        self.assertIn('Codex is not logged in', result['error'])

    @patch('usage_monitor_for_codex.codex_rpc.login_status')
    @patch('usage_monitor_for_codex.codex_rpc.CodexAppServerClient')
    @patch('usage_monitor_for_codex.codex_rpc.CODEX_CLI_PATH')
    def test_fetch_usage_maps_app_server_auth_error_to_login_required(self, mock_path, mock_client, mock_login_status):
        mock_path.is_file.return_value = True
        mock_login_status.return_value = {'state': 'logged_in', 'message': 'Logged in'}
        mock_client.return_value.fetch_usage.side_effect = RuntimeError('codex account authentication required to read rate limits')

        result = fetch_usage()

        self.assertEqual(result['error_code'], 'login_required')
        self.assertEqual(result['action'], 'login')
        self.assertIn('Codex login is required', result['error'])

    @patch('usage_monitor_for_codex.codex_rpc.CodexAppServerClient')
    def test_fetch_profile_uses_client(self, mock_client):
        mock_client.return_value.fetch_profile.return_value = {'account': {'email': 'user@example.com'}}

        result = fetch_profile()

        self.assertEqual(result, {'account': {'email': 'user@example.com'}})


if __name__ == '__main__':
    unittest.main()
