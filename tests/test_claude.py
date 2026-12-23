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
        self.assertNotIn('ai-memory', result.lower())
        self.assertEqual(result.count('## Git branches (git-flow)'), 1)
        self.assertEqual(result, claude.instructions(result))
        self.assertNotIn('Legacy rules.', result)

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
