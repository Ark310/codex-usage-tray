"""
Internationalization
=====================

Loads translations for the detected system language with English fallback.
"""
from __future__ import annotations

import json
import locale
from pathlib import Path
from typing import Any

__all__ = ['LOCALE_DIR', 'detect_lang_code', 'load_translations', 'T']

LOCALE_DIR = Path(__file__).parent.parent / 'locale'


def detect_lang_code(lang: str) -> str:
    """Detect locale file code from system locale string using convention-based lookup.

    Lookup chain: ``{lang}-{REGION}.json`` → ``{lang}.json`` → ``en.json``.
    No mapping required - the locale directory structure *is* the configuration.

    Parameters
    ----------
    lang : str
        System locale string, e.g. ``'de_DE'`` or ``'German_Germany'``.

    Returns
    -------
    str
        Locale file code (without ``.json``).
    """
    normalized = locale.normalize(lang).split('.')[0]
    parts = normalized.split('_', 1)
    base = parts[0].lower()

    # On Windows, os.getlocale() returns e.g. 'German_Germany', and locale.normalize() fails to rewrite it to an ISO code,
    # so base becomes 'german'. Re-split using 'german' to hopefully trigger a match.
    if len(base) > 3:
        base = locale.normalize(parts[0]).split('.')[0].split('_')[0].lower()

    # Manual overrides for Windows locales that do not normalize cleanly to ISO codes.
    if base == 'ukrainian':
        base = 'uk'

    region = parts[1] if len(parts) > 1 and len(base) <= 3 else ''

    if region and (LOCALE_DIR / f'{base}-{region}.json').exists():
        return f'{base}-{region}'
    if (LOCALE_DIR / f'{base}.json').exists():
        return base

    return 'en'


def load_translations() -> dict[str, Any]:
    """Load translations for the configured or detected system language, fallback to English."""
    from .settings import LANGUAGE

    fallback = json.loads((LOCALE_DIR / 'en.json').read_text(encoding='utf-8'))

    if LANGUAGE:
        lang_file = LOCALE_DIR / f'{LANGUAGE}.json'
        if lang_file.exists():
            return {**fallback, **json.loads(lang_file.read_text(encoding='utf-8'))}

    lang = locale.getlocale()[0] or ''
    lang_code = detect_lang_code(lang)

    if lang_code == 'en':
        return fallback
    return {**fallback, **json.loads((LOCALE_DIR / f'{lang_code}.json').read_text(encoding='utf-8'))}


T: dict[str, Any] = load_translations()
T.update({
    'popup_title': 'Usage Monitor for Codex',
    'menu_show': 'Show Codex Usage',
    'tooltip_title': 'Codex Usage',
    'connection_error': 'Could not connect to Codex app-server.',
    'auth_expired': 'Session unavailable - please open Codex and log in again.',
    'auth_expired_label': 'Codex Session Unavailable',
    'auth_expired_short': 'Please open Codex to refresh your session.',
    'no_token': 'Codex is not logged in. Run codex login first.',
    'warn_no_token': 'WARNING: Codex is not logged in.',
    'warn_login': 'Please install Codex and run codex login first.',
    'notify_reset': 'Your quota has been reset. Codex is ready to use again.',
    'already_running': 'Usage Monitor for Codex v{running_version} is already running.\n\nDo you want to replace the running instance?',
    'codex_cli': 'CODEX CLI',
    'docs': 'Docs',
    'open_codex_login': 'Open Codex Login',
})
