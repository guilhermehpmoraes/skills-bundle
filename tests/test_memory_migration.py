import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] /
          'skills/ai-memory/scripts/migrate_native_memory.py')
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location('migrate_native_memory', SCRIPT)
migration = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(migration)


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

    def test_plan_deduplicates_same_markdown_in_codex_v1_and_v2_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            sources = [base / 'memories', base / 'memories_v2']
            for source in sources:
                source.mkdir()
                (source / 'memory_summary.md').write_text('# Summary\nSame note.\n', encoding='utf-8')

            plan = migration.build_plan(sources)

            self.assertEqual(len(plan), 1)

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
