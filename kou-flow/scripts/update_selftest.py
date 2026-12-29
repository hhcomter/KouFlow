"""Regression fixtures for trusted local ZIP updates and interruption recovery."""
import hashlib
import json
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import skill_guard as guard
import safe_update as updater


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve(strict=True)  # OS-owned temp aliases (e.g. macOS /var)
        self.target = self.base / "host" / "skills" / "kou-flow"
        self.profile = self.base / "host" / "profile.json"
        self.transaction = self.base / "archive" / "transaction"
        self.transaction.parent.mkdir()
        self.make_skill(self.target, "1.4.2")
        self.profile.write_bytes(b'{"budget":"economy"}\r\n')
        self.profile_before = self.profile.read_bytes()
        self.source = self.base / "candidate"
        self.make_skill(self.source, "1.4.3")
        self.package = self.base / "skill.zip"
        self.write_zip()
    def make_skill(self, root, version):
        (root / "references").mkdir(parents=True)
        (root / "SKILL.md").write_text("# KouFlow v" + version, encoding="utf-8")
        (root / "references" / "commands.json").write_text(
            json.dumps({"routes":[{"command":"/Kou","id":"navigate",
            "aliases":["Go"],"reference":"SKILL.md"}]}), encoding="utf-8")
        manifest = guard.snapshot(root)
        (root / guard.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    def write_zip(self, extra=None, omit=None):
        with zipfile.ZipFile(self.package, "w", zipfile.ZIP_DEFLATED) as z:
            for p in self.source.rglob("*"):
                if p.is_file() and p.relative_to(self.source).as_posix() != omit:
                    z.write(p, "kou-flow/" + p.relative_to(self.source).as_posix())
            if extra:
                z.writestr(*extra)
    def sha(self):
        return hashlib.sha256(self.package.read_bytes()).hexdigest()
    def install(self, digest=None, version="1.4.3"):
        return updater.install_update(self.target, self.package, digest or self.sha(),
                                      version, self.transaction)
    def assert_old_intact(self):
        self.assertEqual(guard.skill_version(self.target), (1,4,2))
        self.assertEqual(self.profile.read_bytes(), self.profile_before)
        self.assertEqual(guard.integrity_errors(self.target, guard.read_manifest(self.target)), [])
    def test_success_preserves_profile_and_backup(self):
        self.install()
        self.assertEqual(guard.skill_version(self.target),(1,4,3))
        self.assertEqual(guard.skill_version(self.transaction / "previous"),(1,4,2))
        self.assertEqual(self.profile.read_bytes(), self.profile_before)
    def test_incorrect_checksum(self):
        with self.assertRaises(ValueError):
            self.install("0"*64)
        self.assert_old_intact()
    def test_mismatched_explicit_version(self):
        with self.assertRaises(ValueError):
            self.install(version="1.4.4")
        self.assert_old_intact()
    def test_downgrade_rejected(self):
        (self.source/"SKILL.md").write_text("# KouFlow v1.4.1",encoding="utf-8")
        (self.source/guard.MANIFEST).write_text(json.dumps(guard.snapshot(self.source)),encoding="utf-8")
        self.write_zip()
        with self.assertRaises(ValueError):
            self.install(version="1.4.1")
        self.assert_old_intact()
    def test_corrupt_zip_rejected(self):
        self.package.write_bytes(b"not a zip")
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_traversal_rejected(self):
        self.write_zip(("kou-flow/../../outside.txt","BAD"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
        self.assertFalse((self.base/"outside.txt").exists())
    def test_backslash_rejected(self):
        self.write_zip(("kou-flow/references\\bad.txt","BAD"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_link_rejected(self):
        item = zipfile.ZipInfo("kou-flow/references/link.md")
        item.create_system = 3
        item.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.write_zip((item,"../SKILL.md"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_case_collision_rejected(self):
        self.write_zip(("kou-flow/skill.md","BAD"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_reserved_name_rejected(self):
        self.write_zip(("kou-flow/CON.txt","BAD"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_manifest_mismatch(self):
        self.write_zip(omit="references/commands.json")
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_rollback_on_switch_error(self):
        original = updater.move_tree
        def fail_once(src, dst):
            if Path(src).name == "staged":
                raise OSError("simulated switch failure")
            return original(src,dst)
        with mock.patch.object(updater,"move_tree",side_effect=fail_once):
            with self.assertRaises(OSError):
                self.install()
        self.assert_old_intact()
    def test_recover_interruption_after_old_moved(self):
        original = updater.move_tree
        def interrupt(src,dst):
            if Path(src).name == "staged":
                raise KeyboardInterrupt
            return original(src,dst)
        with mock.patch.object(updater,"move_tree",side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.install()
        self.assertFalse(self.target.exists())
        updater.recover_update(self.target,self.transaction)
        self.assert_old_intact()
    def test_recover_interruption_after_new_moved(self):
        original = updater.move_tree
        def interrupt(src,dst):
            result=original(src,dst)
            if Path(src).name == "staged":
                raise KeyboardInterrupt
            return result
        with mock.patch.object(updater,"move_tree",side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.install()
        self.assertEqual(guard.skill_version(self.target),(1,4,3))
        updater.recover_update(self.target,self.transaction)
        self.assert_old_intact()
    def test_recovery_respects_committed_install(self):
        self.install()
        updater.recover_update(self.target,self.transaction)
        self.assertEqual(guard.skill_version(self.target), (1,4,3))
        self.assertEqual(self.profile.read_bytes(), self.profile_before)
    def test_refuse_inside_host_skill_parent(self):
        self.transaction=self.target.parent/"transaction"
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_refuse_overlap_source_archive(self):
        self.transaction=self.package
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()

    def test_recover_interruption_before_lock(self):
        with mock.patch.object(updater,"claim_lock",side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.install()
        self.assert_old_intact()
        updater.recover_update(self.target,self.transaction)
        self.assert_old_intact()
    def test_other_updater_lock_refuses_switch(self):
        lock=updater.lock_path(self.target)
        lock.write_text("another transaction",encoding="utf-8")
        with self.assertRaises(FileExistsError):
            self.install()
        self.assertEqual(lock.read_text(encoding="utf-8"),"another transaction")
        self.assert_old_intact()
    def test_rejects_ads_path(self):
        self.write_zip(("kou-flow/note.txt:stream","BAD"))
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()
    def test_rejects_occupied_transaction(self):
        self.transaction.mkdir()
        sentinel=self.transaction/"keep.txt"
        sentinel.write_text("untouched",encoding="utf-8")
        with self.assertRaises(FileExistsError):
            self.install()
        self.assertEqual(sentinel.read_text(encoding="utf-8"),"untouched")
        self.assert_old_intact()
    def test_rejects_source_checkout(self):
        (self.target.parent/".git").mkdir()
        with self.assertRaises(ValueError):
            self.install()
        self.assert_old_intact()

if __name__ == "__main__":
    unittest.main()
