import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import install_claude as claude
import install


class ClaudeProfile(unittest.TestCase):
    def test_instructions_merge(self):
        old = '# Global instructions\n\n## Git branches (git-flow)\n\n- Legacy rules.\n\n## Other\n\nPreserve this.\n'
        result = claude.instructions(old)
        self.assertIn('Preserve this.', result)
        self.assertIn('Desenvolvimento com Claude Code', result)
        self.assertNotIn('memória nativa do Codex', result)
        self.assertNotIn('ai-memory', result.lower())
        self.assertEqual(result.count('## Git branches (git-flow)'), 1)
        self.assertEqual(result, claude.instructions(result))
        self.assertNotIn('Legacy rules.', result)

    def test_windows_merge_preserves_unmanaged_sections(self):
        before = '## Git branches (git-flow)\n\n- Política local.\n'
        after = '\n## Outra seção\n'
        old = before + install.BEGIN + '\nOld\n' + install.END + after
        result = claude.windows_instructions(old)
        self.assertTrue(result.startswith(before + install.BEGIN))
        self.assertTrue(result.endswith(install.END + after))
        self.assertNotIn('Old', result)
        self.assertEqual(result.count('## Git branches (git-flow)'), 1)
        self.assertIn('Desenvolvimento com Claude Code', result)
        self.assertIn('Superpowers', result)
        self.assertIn(install.execution_policy('claude'), result)
        self.assertEqual(result, claude.windows_instructions(result))
        with self.assertRaisesRegex(ValueError, 'CLAUDE.md'):
            claude.windows_instructions(install.BEGIN)

    def test_windows_only_publishes_instructions_and_checks_policy(self):
        with tempfile.TemporaryDirectory() as path:
            home = Path(path)
            config = home/'.claude'
            config.mkdir()
            original = '# Instruções locais\n'
            profile = config/'CLAUDE.md'
            profile.write_text(original, encoding='utf-8')
            settings = config/'settings.json'
            settings.write_bytes(b'{"autoMemoryEnabled":false}')
            claude.apply(home, None, None, simulate=True, native_windows=True)
            self.assertEqual({p.name for p in config.iterdir()}, {'CLAUDE.md', 'settings.json', 'backups'})
            self.assertEqual(settings.read_bytes(), b'{"autoMemoryEnabled":false}')
            backups = list((config/'backups').rglob('CLAUDE.md'))
            self.assertEqual([p.read_text(encoding='utf-8') for p in backups], [original])
            text = profile.read_text(encoding='utf-8')
            self.assertTrue(text.startswith(original))
            self.assertNotIn('git-flow', text.lower())
            profile.write_text(text.replace(install.execution_policy('claude'), ''), encoding='utf-8')
            with self.assertRaises(ValueError):
                claude.check(home, None, simulate=True, native_windows=True)

    def test_windows_preserves_instructions_saved_during_plugin_update(self):
        with tempfile.TemporaryDirectory() as path:
            home = Path(path)
            profile = home/'.claude/CLAUDE.md'
            profile.parent.mkdir()

            def save_during_update(exe, update=False):
                if update:
                    profile.write_text('Equipe\n', encoding='utf-8')

            with patch.object(claude, 'plugin_ready', side_effect=save_during_update):
                claude.apply(home, 'claude.exe', None, simulate=False, native_windows=True)
            self.assertTrue(profile.read_text(encoding='utf-8').startswith('Equipe\n'))

    def test_windows_rejects_disabled_plugin_before_publishing(self):
        with tempfile.TemporaryDirectory() as path:
            home = Path(path)
            plugin = {'id': 'superpowers@superpowers-marketplace', 'enabled': False}
            disabled = subprocess.CompletedProcess([], 0, stdout=json.dumps([plugin]))
            with patch('subprocess.run', return_value=disabled):
                with self.assertRaisesRegex(ValueError, 'desativado'):
                    claude.apply(home, 'claude.exe', None, simulate=False, native_windows=True)
            self.assertFalse((home/'.claude/CLAUDE.md').exists())

    @unittest.skipUnless(os.name == 'nt', 'CLI do Windows')
    def test_windows_simulation_without_wsl_or_claude(self):
        with tempfile.TemporaryDirectory() as path:
            env = dict(os.environ, USERPROFILE=path, HOME=path, PATH='', CLAUDE_CONFIG_DIR='')
            result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(install.ROOT/'install_claude.py'),
                                     'simulate', '--native-windows'], env=env, capture_output=True,
                                    encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((Path(path)/'.claude').exists())

    def test_settings(self):
        original = {'model': 'existing', 'permissions': {'allow': ['Read']}, 'enabledPlugins': {'other': True}}
        updated = json.loads(claude.settings(json.dumps(original)))
        self.assertEqual(updated, original | {'autoMemoryEnabled': True})
        self.assertEqual(claude.settings(json.dumps(updated)), claude.settings(json.dumps(original)))

    def test_adapt_rewrites_skill_paths_for_claude(self):
        with tempfile.TemporaryDirectory() as path:
            stage = Path(path)
            for name in claude.CLAUDE_SKILLS:
                (stage/name).mkdir()
                src = install.ROOT/'skills'/name/'SKILL.md'
                (stage/name/'SKILL.md').write_bytes(src.read_bytes())
            claude.adapt(stage)
            for name in claude.CLAUDE_SKILLS:
                md = (stage/name/'SKILL.md').read_text(encoding='utf-8')
                self.assertNotIn('.agents/skills/', md)
                self.assertNotIn('allowed-tools:', md.split('---')[1])
                self.assertNotIn('ai-memory', md.lower())


if __name__ == '__main__':
    unittest.main()
