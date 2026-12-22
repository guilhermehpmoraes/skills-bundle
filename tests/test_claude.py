import json
import tempfile
from pathlib import Path
import unittest

import install_claude as claude
import install


class ClaudeProfile(unittest.TestCase):
    def test_instructions_merge(self):
        old = '# Global instructions\n\n## Git branches (git-flow)\n\n- Legacy rules.\n\n## Other\n\nPreserve this.\n'
        result = claude.instructions(old)
        self.assertIn('Preserve this.', result)
        self.assertIn('Desenvolvimento com Claude Code', result)
        self.assertIn('~/.local/share/claude-ai-memory', result)
        self.assertEqual(result.count('## Git branches (git-flow)'), 1)
        self.assertEqual(result, claude.instructions(result))
        self.assertNotIn('Legacy rules.', result)

    def test_settings(self):
        original = {'model': 'existing', 'permissions': {'allow': ['Read']}, 'enabledPlugins': {'other': True}}
        updated = json.loads(claude.settings(json.dumps(original)))
        self.assertEqual(updated, original | {'autoMemoryEnabled': False})
        self.assertEqual(claude.settings(json.dumps(updated)), claude.settings(json.dumps(original)))

    def test_adapt_isolates_store_and_host_paths(self):
        with tempfile.TemporaryDirectory() as path:
            stage = Path(path)
            for name in claude.CLAUDE_SKILLS:
                (stage/name).mkdir()
                src = install.ROOT/'skills'/name/'SKILL.md'
                (stage/name/'SKILL.md').write_bytes(src.read_bytes())
            memory = stage/'ai-memory/scripts'
            memory.mkdir()
            original = install.ROOT/'skills/ai-memory/scripts/notas.py'
            (memory/'notas.py').write_bytes(original.read_bytes())
            migrator = install.ROOT/'skills/ai-memory/scripts/migrate_native_memory.py'
            (memory/'migrate_native_memory.py').write_bytes(migrator.read_bytes())
            claude.adapt(stage)
            for name in claude.CLAUDE_SKILLS:
                md = (stage/name/'SKILL.md').read_text(encoding='utf-8')
                self.assertNotIn('.agents/skills/', md)
                self.assertNotIn('allowed-tools:', md.split('---')[1])
            text = (memory/'notas.py').read_text(encoding='utf-8')
            self.assertIn('"claude-ai-memory"', text)
            self.assertNotIn('"codex-ai-memory"', text)
            self.assertIn('"codex-ai-memory"', original.read_text(encoding='utf-8'))
            adapted = (memory/'migrate_native_memory.py').read_text(encoding='utf-8')
            self.assertIn('"claude-ai-memory"', adapted)
            self.assertNotIn('"codex-ai-memory"', adapted)
            self.assertIn('"claude-dev"', adapted)
            self.assertNotIn('"codex-dev"', adapted)
            self.assertIn('AGENT_LABEL = "Claude Code"', adapted)
            self.assertIn('AGENT_LABEL = "Codex"', migrator.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
