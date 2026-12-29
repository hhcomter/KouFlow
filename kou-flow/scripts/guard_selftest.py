"""Regression tests for immutable installed skills and complete single-file releases."""
import importlib.util
import tempfile
import subprocess
import os
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("skill_guard", HERE / "skill_guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve(strict=True)  # OS-owned temp aliases (e.g. macOS /var)
        self.root = self.base / "installed" / "kou-flow"
        (self.root / "references").mkdir(parents=True)
        (self.root / "SKILL.md").write_text("# skill body v1.4.2", encoding="utf-8")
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
        self.assertEqual(guard.missing_modules(self.root, "# skill body v1.4.2"), ["references/release-gate.md"])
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

    def test_manifest_rejects_invalid_shape(self):
        (self.root / guard.MANIFEST).write_text("[]", encoding="utf-8")
        with self.assertRaises(ValueError):
            guard.read_manifest(self.root)
    def test_manifest_rejects_duplicate_keys(self):
        (self.root / guard.MANIFEST).write_text('{"SKILL.md":"a","SKILL.md":"b"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            guard.read_manifest(self.root)
    def test_manifest_rejects_path_traversal(self):
        (self.root / guard.MANIFEST).write_text(json.dumps({"../outside.txt":"0"*64}), encoding="utf-8")
        with self.assertRaises(ValueError):
            guard.read_manifest(self.root)
    def test_blocks_hard_link(self):
        target=self.root/"SKILL.md"
        linked=self.base/"linked.md"
        try:
            os.link(target,linked)
        except OSError:
            self.skipTest("Hard links unavailable")
        self.assertTrue(guard.overlaps(linked,self.root))
        with self.assertRaises(ValueError):
            guard.snapshot(self.root)
    def test_rejects_symbolic_link(self):
        target=self.base/"other.txt"
        target.write_text("external",encoding="utf-8")
        try:
            (self.root/"link.txt").symlink_to(target)
        except OSError:
            if os.name != "nt":
                self.skipTest("Symbolic links unavailable")
            directory=self.base/"junction-target"
            directory.mkdir()
            result=subprocess.run(["cmd","/c","mklink","/J",str(self.root/"junction"),str(directory)],capture_output=True)
            if result.returncode:
                self.skipTest("Symbolic links and junctions unavailable")
        with self.assertRaises(ValueError):
            guard.snapshot(self.root)
    def test_universal_includes_modifiers(self):
        command_path=self.root/"references/commands.json"
        command_path.write_text(json.dumps({"routes":[{"id":"navigate","command":"/Kou","aliases":["Go"],"reference":"SKILL.md"}],
            "modifiers":[{"id":"more","command":"/Kou_More","aliases":["More","加強"],"reference":"references/cost.md"}]}),encoding="utf-8")
        generated=guard.make_universal(self.root)
        self.assertIn("/Kou_More",generated)
        self.assertIn("加強", generated)
        self.assertEqual(guard.missing_modules(self.root,generated),[])
        self.assertIn("references/commands.json",guard.missing_modules(self.root,generated.replace("/Kou_More","MISSING")))
    def test_universal_includes_aliases(self):
        command_path=self.root/"references/commands.json"
        command_path.write_text(json.dumps({"routes":[{"id":"navigate","command":"/Kou",
                "aliases":["Go","lighton"],"reference":"SKILL.md"}]}),encoding="utf-8")
        generated=guard.make_universal(self.root)
        self.assertIn("/Kou_Go",generated)
        self.assertIn("/Kou_lighton",generated)
        self.assertIn("references/commands.json",guard.missing_modules(self.root,generated.replace("/Kou_lighton","missing")))


    def test_temp_alias_canonicalized_without_weakening_guard(self):
        physical=self.base/"physical-temp"
        physical.mkdir()
        alias=self.base/"os-temp-alias"
        try:
            alias.symlink_to(physical,target_is_directory=True)
        except OSError:
            if os.name!="nt":
                self.skipTest("Directory symlinks unavailable")
            result=subprocess.run(["cmd","/c","mklink","/J",str(alias),str(physical)],capture_output=True)
            if result.returncode:
                self.skipTest("Directory symlinks and junctions unavailable")
        with tempfile.TemporaryDirectory(dir=str(alias)) as created:
            fixture=Path(created)
            (fixture/"SKILL.md").write_text("# Test v1.0.0",encoding="utf-8")
            with self.assertRaises(ValueError):
                guard.snapshot(fixture)
            canonical=fixture.resolve(strict=True)
            self.assertIn("SKILL.md",guard.snapshot(canonical))

if __name__ == "__main__":
    unittest.main()
