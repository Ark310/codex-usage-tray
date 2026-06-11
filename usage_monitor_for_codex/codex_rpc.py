"""
Codex RPC
=========

Talks to Codex app-server over JSONL JSON-RPC and normalizes account and
rate-limit responses for the tray app.
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .codex_cli import CODEX_CLI_PATH, login_command, login_status

__all__ = ['CodexAppServerClient', 'fetch_profile', 'fetch_usage', 'normalize_account', 'normalize_rate_limits']


class CodexAppServerClient:
    """Small JSON-RPC client for ``codex app-server --stdio``."""

    def __init__(self, codex_path: Path = CODEX_CLI_PATH, *, process_factory: Any = subprocess.Popen) -> None:
        self.codex_path = codex_path
        self._process_factory = process_factory
        self._proc: Any = None
        self._next_id = 1
        self._initialized = False

    def fetch_account_and_usage(self) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        """Fetch normalized account and usage data in one app-server session."""
        try:
            self._ensure_initialized()
            account = self._request('account/read')
            usage = self._request('account/rateLimits/read')
            return normalize_account(account), normalize_rate_limits(usage)
        finally:
            self.close()

    def fetch_profile(self) -> dict[str, Any] | None:
        """Fetch normalized account profile data."""
        try:
            self._ensure_initialized()
            return normalize_account(self._request('account/read'))
        finally:
            self.close()

    def fetch_usage(self) -> dict[str, Any]:
        """Fetch normalized rate-limit usage data."""
        try:
            self._ensure_initialized()
            return normalize_rate_limits(self._request('account/rateLimits/read'))
        finally:
            self.close()

    def close(self) -> None:
        """Terminate the app-server subprocess."""
        proc = self._proc
        if proc is None:
            return
        self._proc = None
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        self._start()
        self._request('initialize', {
            'clientInfo': {
                'name': 'usage_monitor_for_codex',
                'title': 'Usage Monitor for Codex',
                'version': '0.1.0',
            },
            'capabilities': {
                'experimentalApi': True,
                'optOutNotificationMethods': ['thread/started', 'item/agentMessage/delta'],
            },
        })
        self._notify('initialized')
        self._initialized = True

    def _start(self) -> None:
        if self._proc is not None:
            return
        self._proc = self._process_factory(
            [str(self.codex_path), 'app-server', '--stdio'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    def _request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        request_id = self._next_id
        self._next_id += 1
        message: dict[str, Any] = {'id': request_id, 'method': method}
        if params is not None:
            message['params'] = params
        self._write(message)

        while True:
            response = self._read()
            if response.get('id') != request_id:
                continue
            if 'error' in response:
                error = response['error']
                if isinstance(error, dict):
                    raise RuntimeError(str(error.get('message') or error))
                raise RuntimeError(str(error))
            result = response.get('result')
            return result if isinstance(result, dict) else {}

    def _notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        message: dict[str, Any] = {'method': method}
        if params is not None:
            message['params'] = params
        self._write(message)

    def _write(self, message: dict[str, Any]) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise RuntimeError('Codex app-server is not running')
        self._proc.stdin.write(json.dumps(message, separators=(',', ':')) + '\n')
        self._proc.stdin.flush()

    def _read(self) -> dict[str, Any]:
        if self._proc is None or self._proc.stdout is None:
            raise RuntimeError('Codex app-server is not running')
        line = self._proc.stdout.readline()
        if not line:
            raise RuntimeError('Codex app-server closed without a response')
        try:
            response = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError('Codex app-server returned invalid JSON') from exc
        if not isinstance(response, dict):
            raise RuntimeError('Codex app-server returned an invalid response')
        return response


def fetch_usage() -> dict[str, Any]:
    """Fetch Codex subscription usage from app-server."""
    if not CODEX_CLI_PATH.is_file():
        return _error(
            'codex_missing',
            'Codex CLI not found. Install Codex CLI, then run codex login.',
            action='install',
            command=login_command(CODEX_CLI_PATH),
        )

    status = login_status(CODEX_CLI_PATH)
    if status.get('state') == 'not_logged_in':
        return _error(
            'login_required',
            f'Codex is not logged in. Run {status.get("command", "codex login")} first.',
            action='login',
            command=status.get('command') or login_command(CODEX_CLI_PATH),
            details=status.get('message', ''),
        )
    if status.get('state') in {'missing', 'error'}:
        return _error(
            'login_status_error',
            status.get('message') or 'Could not check Codex login status.',
            action='login',
            command=status.get('command') or login_command(CODEX_CLI_PATH),
        )

    try:
        return CodexAppServerClient().fetch_usage()
    except Exception as exc:
        message = str(exc)[:200] or 'Codex app-server error'
        if _is_auth_error(message):
            return _error(
                'login_required',
                'Codex login is required before rate limits can be read.',
                action='login',
                command=login_command(CODEX_CLI_PATH),
                details=message,
            )
        return _error('app_server_error', message)


def fetch_profile() -> dict[str, Any] | None:
    """Fetch Codex account profile from app-server."""
    if not CODEX_CLI_PATH.is_file():
        return None
    try:
        return CodexAppServerClient().fetch_profile()
    except Exception:
        return None


def _error(
    error_code: str,
    message: str,
    *,
    action: str | None = None,
    command: str | None = None,
    details: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        'error': message,
        'error_code': error_code,
    }
    if action:
        result['action'] = action
    if command:
        result['command'] = command
    if details:
        result['details'] = details
    return result


def _is_auth_error(message: str) -> bool:
    text = message.lower()
    return any(fragment in text for fragment in (
        'authentication required',
        'not logged in',
        'login required',
        'unauthorized',
    ))


def normalize_rate_limits(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize Codex rate-limit payloads into the tray app usage shape."""
    limits = _select_rate_limits(payload)
    if not limits:
        return {'error': 'Codex rate limits unavailable'}

    result: dict[str, Any] = {}
    primary = _normalize_window(limits.get('primary'), default_period_seconds=5 * 3600)
    if primary is not None:
        result['five_hour'] = primary

    secondary = _normalize_window(limits.get('secondary'), default_period_seconds=7 * 24 * 3600)
    if secondary is not None:
        result['seven_day'] = secondary

    plan = limits.get('planType') or payload.get('planType')
    if plan:
        result['plan_type'] = plan

    reached = limits.get('rateLimitReachedType')
    if reached:
        result['rate_limit_reached_type'] = reached

    extra = _normalize_individual_limit(limits.get('individualLimit')) or _normalize_credits(limits.get('credits'))
    if extra is not None:
        result['extra_usage'] = extra

    if not any(key in result for key in ('five_hour', 'seven_day')):
        return {'error': 'Codex rate limits unavailable'}
    return result


def normalize_account(payload: dict[str, Any] | None) -> dict[str, Any] | None:
    """Normalize Codex account data into the popup's existing profile shape."""
    if not payload:
        return None

    account = payload.get('account') if isinstance(payload.get('account'), dict) else payload
    email = account.get('email', '') if isinstance(account, dict) else ''
    uuid = (account.get('id') or account.get('uuid') or '') if isinstance(account, dict) else ''
    plan = payload.get('planType') or payload.get('plan_type') or ''
    if isinstance(account, dict):
        plan = account.get('planType') or account.get('plan_type') or plan
    if isinstance(payload.get('organization'), dict):
        plan = payload['organization'].get('organization_type') or plan

    return {
        'account': {'email': email, 'uuid': uuid},
        'organization': {'organization_type': plan},
    }


def _select_rate_limits(payload: dict[str, Any]) -> dict[str, Any]:
    by_limit_id = payload.get('rateLimitsByLimitId')
    if isinstance(by_limit_id, dict) and isinstance(by_limit_id.get('codex'), dict):
        return by_limit_id['codex']
    limits = payload.get('rateLimits')
    return limits if isinstance(limits, dict) else {}


def _normalize_window(value: object, *, default_period_seconds: int) -> dict[str, Any] | None:
    if not isinstance(value, dict) or value.get('usedPercent') is None:
        return None

    entry: dict[str, Any] = {
        'utilization': float(value.get('usedPercent') or 0),
        'resets_at': _timestamp_to_iso(value.get('resetsAt')),
    }
    duration = value.get('windowDurationMins')
    if isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration > 0:
        entry['period_seconds'] = int(duration * 60)
    else:
        entry['period_seconds'] = default_period_seconds
    return entry


def _timestamp_to_iso(value: object) -> str:
    try:
        if isinstance(value, str):
            value = float(value)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return ''
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    except (OSError, OverflowError, ValueError):
        return ''


def _normalize_credits(value: object) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None

    balance = value.get('balance')
    granted = value.get('granted') or value.get('total')
    if not isinstance(balance, (int, float)) or isinstance(balance, bool):
        return None
    if not isinstance(granted, (int, float)) or isinstance(granted, bool) or granted <= 0:
        return None

    return {
        'is_enabled': True,
        'used_credits': float(max(granted - balance, 0)),
        'monthly_limit': float(granted),
    }


def _normalize_individual_limit(value: object) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None

    used = value.get('used')
    limit = value.get('limit')
    if not isinstance(used, (int, float)) or isinstance(used, bool):
        return None
    if not isinstance(limit, (int, float)) or isinstance(limit, bool) or limit <= 0:
        return None

    return {
        'is_enabled': True,
        'used_credits': float(used),
        'monthly_limit': float(limit),
    }
