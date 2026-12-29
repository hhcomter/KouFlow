"""Regression tests for immutable installed skills and complete single-file releases."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("skill_guard", HERE / "skill_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "installed" / "kou-flow"
        (self.root / "references").mkdir(parents=True)
        (self.root / "SKILL.md").write_text("skill body v1.4.2", encoding="utf-8")
        (self.root / "references" / "release-gate.md").write_text("release rules", encoding="utf-8")
    def tearDown(self):
        self.tmp.cleanup()
    def test_blocks_installed(self):
        self.assertTrue(guard.overlaps(self.root / "SKILL.md", self.root))
    def test_blocks_ancestor(self):
        self.assertTrue(guard.overlaps(self.root.parent, self.root))
    def test_blocks_skill_dir(self):
        self.assertTrue(guard.overlaps(self.root, self.root))
    def test_allows_project(self):
        self.assertFalse(guard.overlaps(self.base / "project", self.root))
    def test_allows_sibling(self):
        self.assertFalse(guard.overlaps(self.root.parent / "kou-flow-dev", self.root))
    def test_rejects_missing_module(self):
        self.assertEqual(guard.missing_modules(self.root, "skill body v1.4.2"), ["references/release-gate.md"])
    def test_complete_universal(self):
        self.assertEqual(guard.missing_modules(self.root, guard.make_universal(self.root)), [])
    def test_detects_changed_core(self):
        manifest = guard.snapshot(self.root)
        (self.root / "SKILL.md").write_text("changed", encoding="utf-8")
        self.assertIn("SKILL.md", guard.integrity_errors(self.root, manifest))
    def test_detects_removed_gate(self):
        manifest = guard.snapshot(self.root)
        (self.root / "references" / "release-gate.md").unlink()
        self.assertIn("references/release-gate.md", guard.integrity_errors(self.root, manifest))
    def test_detects_unexpected_file(self):
        manifest = guard.snapshot(self.root)
        (self.root / "references" / "extra.md").write_text("extra", encoding="utf-8")
        self.assertIn("references/extra.md", guard.integrity_errors(self.root, manifest))
    def test_ignores_python_cache(self):
        manifest = guard.snapshot(self.root)
        (self.root / "__pycache__").mkdir()
        (self.root / "__pycache__" / "cache.pyc").write_bytes(b"temp")
        self.assertEqual(guard.integrity_errors(self.root, manifest), [])
    def test_normalizes_git_line_endings(self):
        p = self.root / "SKILL.md"
        p.write_bytes(b"line 1\nline 2\n")
        manifest = guard.snapshot(self.root)
        p.write_bytes(b"line 1\r\nline 2\r\n")
        self.assertEqual(guard.integrity_errors(self.root, manifest), [])
    def test_blocks_parent_traversal(self):
        self.assertTrue(guard.overlaps(self.root / "references" / ".." / "SKILL.md", self.root))
    def test_valid_manifest(self):
        self.assertEqual(guard.integrity_errors(self.root, guard.snapshot(self.root)), [])

if __name__ == "__main__":
    unittest.main()
