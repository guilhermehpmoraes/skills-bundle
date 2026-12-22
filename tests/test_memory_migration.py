import importlib.util
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] /
          'skills/ai-memory/scripts/migrate_native_memory.py')
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location('migrate_native_memory', SCRIPT)
migration = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(migration)
import notas


class NativeMemoryMigration(unittest.TestCase):
    def test_plan_refuses_a_source_that_contains_or_is_the_ai_memory_store(self):
        with self.assertRaisesRegex(ValueError, 'banco do AI Memory'):
            migration.build_plan([Path.home()])

    def test_plan_imports_markdown_without_changing_source_and_is_stable(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'memories'
            source.mkdir()
            memory = source / 'MEMORY.md'
            memory.write_text('# User preferences\n\nKeep tests focused.\n', encoding='utf-8')
            (source / 'raw-session.jsonl').write_text('{"content":"private transcript"}\n', encoding='utf-8')

            first = migration.build_plan([source])
            second = migration.build_plan([source])

            self.assertEqual(len(first), 1)
            self.assertEqual(first[0].source_relative, 'MEMORY.md')
            self.assertIn('# User preferences\n\nKeep tests focused.', first[0].body)
            self.assertEqual(first[0].path, second[0].path)
            self.assertEqual(memory.read_text(encoding='utf-8'), '# User preferences\n\nKeep tests focused.\n')
            self.assertNotIn('private transcript', first[0].body)

    def test_plan_applies_explicit_include_patterns(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'claude-project' / 'memory'
            source.mkdir(parents=True)
            (source / 'MEMORY.md').write_text('# Index\n', encoding='utf-8')
            (source / 'testing.md').write_text('# Testing\n', encoding='utf-8')

            plan = migration.build_plan([source], include=['testing.md'])

            self.assertEqual([page.source_relative for page in plan], ['testing.md'])

    def test_plan_preserves_identical_notes_from_different_project_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            sources = [base / 'memories', base / 'memories_v2']
            for source in sources:
                source.mkdir()
                (source / 'memory_summary.md').write_text('# Summary\nSame note.\n', encoding='utf-8')

            plan = migration.build_plan(sources)

            self.assertEqual(len(plan), 2)
            self.assertNotEqual(plan[0].path, plan[1].path)

    def test_codex_discovery_finds_both_global_memory_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            codex_home = home / '.codex'
            codex_home.mkdir()
            (codex_home / 'memories').mkdir()
            (codex_home / 'memories_v2').mkdir()
            with patch.dict(os.environ, {'CODEX_HOME': str(codex_home)}):
                sources = migration.discover_sources('Codex', home=home)

            self.assertEqual(sources, [codex_home / 'memories', codex_home / 'memories_v2'])

    def test_claude_discovery_finds_global_instructions_and_all_project_memories(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / '.claude'
            (config / 'projects' / 'project-one' / 'memory').mkdir(parents=True)
            (config / 'projects' / 'project-two' / 'memory').mkdir(parents=True)
            (config / 'CLAUDE.md').write_text('# Global Claude memory\n', encoding='utf-8')
            custom = Path(folder) / 'custom-memory'
            custom.mkdir()
            (config / 'settings.json').write_text(
                '{"autoMemoryDirectory": "' + str(custom) + '"}', encoding='utf-8')
            with patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(config)}):
                sources = migration.discover_sources('Claude Code', home=Path(folder))

            self.assertEqual(sources, [
                config / 'CLAUDE.md',
                config / 'projects' / 'project-one' / 'memory',
                config / 'projects' / 'project-two' / 'memory',
                custom,
            ])

    def test_plan_accepts_a_single_global_markdown_file_as_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'CLAUDE.md'
            source.write_text('# Preferences\n', encoding='utf-8')

            plan = migration.build_plan([source])

            self.assertEqual(len(plan), 1)
            self.assertEqual(plan[0].source_relative, 'CLAUDE.md')

    def test_missing_page_json_rpc_error_is_treated_as_absent(self):
        for message in ("{'message': 'Página não encontrada'}", "{'message': 'page not found'}"):
            with self.subTest(message=message), patch.object(migration, 'rpc', side_effect=RuntimeError(message)):
                self.assertIsNone(migration.imported_body(object(), 'notes/new.md', {}, 1))

    def test_unrelated_json_rpc_error_is_not_swallowed(self):
        with patch.object(migration, 'rpc', side_effect=RuntimeError('permission denied')):
            with self.assertRaisesRegex(RuntimeError, 'permission denied'):
                migration.imported_body(object(), 'notes/new.md', {}, 1)

    def test_global_memory_scope_is_stable_across_projects_and_agent_profiles(self):
        first = notas.project_scopes(Path('/repo/chef-ai'))
        second = notas.project_scopes(Path('/repo/chefai-api'))

        self.assertNotEqual(first[0][1]['project'], second[0][1]['project'])
        self.assertEqual(first[1][1], second[1][1])
        self.assertEqual(first[1][1]['project'], migration.GLOBAL_PROJECT)

    def test_read_queries_include_project_and_global_collections(self):
        calls = []

        def reply(process, method, params, request_id):
            calls.append(params['arguments'])
            return {'content': [{'type': 'text', 'text': 'some notes'}]}

        with patch.object(notas, 'rpc', side_effect=reply):
            results = notas.query_scopes(
                object(), 'memory_recent',
                {'limit': 8, 'scopes': notas.project_scopes(Path('/repo/chef-ai'))}, 2)

        self.assertEqual(len(results), 2)
        self.assertNotEqual(calls[0]['project'], calls[1]['project'])
        self.assertEqual(calls[1]['project'], migration.GLOBAL_PROJECT)

    def test_plan_rejects_oversized_or_undecodable_memory_before_import(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'memories'
            source.mkdir()
            (source / 'too-large.md').write_text('x' * (migration.MAX_FILE_CHARS + 1), encoding='utf-8')

            with self.assertRaisesRegex(ValueError, 'too-large.md'):
                migration.build_plan([source])

            (source / 'too-large.md').unlink()
            (source / 'invalid.md').write_bytes(b'\xff')
            with self.assertRaisesRegex(ValueError, 'invalid.md'):
                migration.build_plan([source])

    def test_existing_page_is_idempotent_only_while_its_body_matches(self):
        page = migration.ImportPage(Path('/source'), 'MEMORY.md', 'notes/native-id.md',
                                    '# Imported\n\nSHA-256 da origem: `abc`\n', 'abc')

        self.assertTrue(migration.page_is_unchanged(page.body, page))
        self.assertTrue(migration.page_is_unchanged(page.body.rstrip(), page))
        self.assertFalse(migration.page_is_unchanged(page.body + '\nManual change.\n', page))

    def test_redacted_page_is_idempotent_only_when_unredacted_text_matches(self):
        body = ('# Imported\nCredential file: /home/dev/.ssh/key\n'
                'Header: Bearer example-secret\nKeep this note.\n')
        page = migration.ImportPage(Path('/source'), 'MEMORY.md', 'notes/native-id.md', body, 'abc')
        redacted = body.replace('/home/dev/.ssh/key', '[REDACTED:credential_path]')
        redacted = redacted.replace('Bearer example-secret', '[REDACTED:bearer_token]')

        self.assertTrue(migration.page_is_unchanged(redacted, page))
        self.assertTrue(migration.page_is_unchanged(body.replace('/home/dev/.ssh/key', '[REDACTED]'), page))
        self.assertFalse(migration.page_is_unchanged(redacted.replace('Keep this note.', 'Altered note.'), page))

    def test_plan_skips_symlinked_files(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            source = base / 'memories'
            source.mkdir()
            outside = base / 'outside.md'
            outside.write_text('# Outside\n', encoding='utf-8')
            try:
                (source / 'linked.md').symlink_to(outside)
                (source / 'linked-folder').symlink_to(base, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest('Symlinks are unavailable in this environment.')

            self.assertEqual(migration.build_plan([source]), [])


if __name__ == '__main__':
    unittest.main()
