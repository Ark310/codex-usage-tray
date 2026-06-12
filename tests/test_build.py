"""
Build Script Tests
==================

Tests for build target routing.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch

import build as build_mod


class TestBuildTargets(unittest.TestCase):
    """Tests for build.py target selection."""

    def test_codex_default_uses_gui_cx_freeze_folder_exe(self):
        target = build_mod.TARGETS['codex']

        self.assertEqual(target['setup'].name, 'setup_cx_freeze_codex.py')
        self.assertEqual(target['exe'].parts[-2:], ('UsageMonitorForCodex', 'UsageMonitorForCodex.exe'))

    def test_codex_pyinstaller_target_is_explicit(self):
        target = build_mod.TARGETS['codex-pyinstaller']

        self.assertEqual(target['spec'].name, 'usage_monitor_for_codex_portable.spec')
        self.assertEqual(target['exe'].parts[-2:], ('UsageMonitorForCodex', 'UsageMonitorForCodex.exe'))

    def test_codex_pyinstaller_uses_flat_onedir_layout(self):
        spec_text = build_mod.TARGETS['codex-pyinstaller']['spec'].read_text(encoding='utf-8')

        self.assertIn("contents_directory='.'", spec_text)
        self.assertIn('console=True', spec_text)
        self.assertIn("'numpy'", spec_text)
        self.assertIn("'yaml'", spec_text)

    def test_codex_onefile_target_is_explicit(self):
        target = build_mod.TARGETS['codex-onefile']

        self.assertEqual(target['spec'].name, 'usage_monitor_for_codex.spec')
        self.assertEqual(target['exe'].name, 'UsageMonitorForCodex.exe')

    def test_codex_cx_freeze_excludes_unneeded_heavy_packages(self):
        from setup_cx_freeze_codex import build_exe_options

        excludes = set(build_exe_options['excludes'])

        self.assertIn('numpy', excludes)
        self.assertIn('pandas', excludes)
        self.assertIn('scipy', excludes)
        self.assertIn('yaml', excludes)

    def test_codex_cx_freeze_places_data_files_where_frozen_app_reads_them(self):
        from setup_cx_freeze_codex import build_exe_options

        include_files = dict(build_exe_options['include_files'])

        self.assertEqual(include_files['locale'], 'lib/locale')
        self.assertEqual(include_files['usage_monitor_for_codex/popup'], 'lib/usage_monitor_for_codex/popup')

    @patch('build.shutil.rmtree')
    @patch('build.subprocess.check_call')
    def test_build_runs_selected_target(self, mock_check_call, mock_rmtree):
        with patch.object(build_mod.Path, 'exists', return_value=True), \
             patch.object(build_mod.Path, 'stat') as mock_stat:
            mock_stat.return_value.st_size = 10 * 1024 * 1024

            build_mod.build('codex')

        args = mock_check_call.call_args[0][0]
        self.assertEqual(args[:3], [build_mod.sys.executable, str(build_mod.TARGETS['codex']['setup']), 'build_exe'])
        self.assertEqual(args[-2:], ['--build-exe', str(build_mod.TARGETS['codex']['exe'].parent)])
        mock_rmtree.assert_called_once_with(build_mod.TARGETS['codex']['exe'].parent)

    def test_clean_dist_dir_rejects_dist_root(self):
        with self.assertRaisesRegex(RuntimeError, 'outside dist'):
            build_mod._clean_dist_dir(build_mod.DIST)


if __name__ == '__main__':
    unittest.main()
