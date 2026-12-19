import tempfile
import tomllib
import unittest
from pathlib import Path

import install


class Profiles(unittest.TestCase):
    def test_both_profiles(self):
        for target, expected in [('windows', 21), ('wsl', 24)]:
            names = install.names(target)
            self.assertEqual(len(set(names + install.SUPERPOWERS)), expected)
            self.assertEqual('ai-memory' in names, target == 'wsl')
            for name in names:
                self.assertTrue((install.ROOT / 'skills' / name / 'SKILL.md').is_file())

    def test_merge_is_scoped(self):
        for target in ('windows', 'wsl'):
            original = '# Minha equipe\n\nUse a branch do projeto.\n'
            once = install.instructions(original, target)
            self.assertTrue(once.startswith(original))
            self.assertEqual(once, install.instructions(once, target))
            self.assertNotIn('gpt-', once.lower())
            self.assertEqual(once.count('## Git branches (git-flow)'), int(target == 'wsl'))
            self.assertEqual(once.count('codex-dev-bundle:inicio'), 1)
        with self.assertRaises(ValueError):
            install.instructions('<!-- codex-dev-bundle:inicio -->', 'wsl')

    def test_existing_git_rules(self):
        previous = (install.ROOT / 'profiles/wsl/git-flow.md').read_text(encoding='utf-8')
        self.assertEqual(install.instructions(previous, 'wsl').count(previous.strip()), 1)

    def test_merge_toml(self):
        before = 'model = "my-model"\n[features]\nother = true\n[memories]\nuse_memories = false # keep\n[other]\na = 2\n'
        for target in ('windows','wsl'):
            after = install.settings(before, target)
            data = tomllib.loads(after)
            self.assertEqual(data['memories']['use_memories'], target == 'windows')
            self.assertEqual(data['memories']['generate_memories'], target == 'windows')
            self.assertTrue(data['features']['other'])
            self.assertEqual(data['other'], {'a': 2})
            self.assertIn('# keep', after)
            self.assertEqual(after, install.settings(after, target))
            self.assertEqual(data['model'], 'my-model')
            self.assertEqual(install.settings('',target), install.settings(install.settings('',target),target))

    def test_wrong_download_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad'
            path.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                install.check_hash(path, '0'*64)

    def test_backup_and_noop(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            old = home / 'skills' / 'caveman'
            old.mkdir(parents=True)
            (old/'mine').write_bytes(b'original')
            new = home / 'stage'
            new.mkdir()
            (new/'mine').write_bytes(b'new')
            backup = home/'backup'
            install.publish([(new,old)],home,backup)
            self.assertEqual((backup/'skills/caveman/mine').read_bytes(),b'original')
            self.assertEqual((old/'mine').read_bytes(),b'new')
            install.publish([(old,old)],home,home/'noop')
            self.assertFalse((home/'noop').exists())

if __name__ == '__main__':
    unittest.main()
