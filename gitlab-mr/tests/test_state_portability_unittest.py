"""Native state-journal regression tests runnable without pytest (Python 3.10+)."""
from __future__ import annotations

import importlib
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "lib"
sys.path.insert(0, str(LIB))


class StatePortabilityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "state.json"
        try:
            self.io = importlib.import_module("drive_state_io")
        except ImportError as error:
            self.fail(f"state journal must import on this supported host: {error}")

    def create(self):
        self.io.create(self.path, {"mr_iid": 1, "project_path": "a/b", "history": [],
                                   "last_snapshot": {"head_sha": "a" * 40}})

    def append(self, value=1):
        self.io.append_event(self.path, {"round": value}, mr_iid=1, project_path="a/b")

    def child(self, body, *args):
        return subprocess.Popen([sys.executable, "-X", "utf8", "-c",
            "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "import drive_state_io as io; p=Path(sys.argv[2]); " + body,
            str(LIB), str(self.path), *args], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)

    def test_create_append_and_private_permissions(self):
        self.create()
        self.append()
        self.assertEqual(json.loads(self.path.read_text())["history"], [{"round": 1}])
        if os.name == "nt":
            self.io._check_windows_file(self.path)
            self.io._check_windows_file(self.io.lock_path(self.path))
        else:
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_multiprocess_writers_preserve_every_event(self):
        self.create()
        with self.io.locked(self.path):
            children = [self.child("io.append_event(p, {'round': int(sys.argv[3])}, "
                                  "mr_iid=1, project_path='a/b')", str(i)) for i in range(4)]
        for child in children:
            stdout, stderr = child.communicate(timeout=60)
            self.assertEqual(child.returncode, 0, stdout + stderr)
        self.assertEqual(sorted(x["round"] for x in json.loads(self.path.read_text())["history"]),
                         [0, 1, 2, 3])

    def test_first_lock_creation_is_shared_by_concurrent_processes(self):
        counter = self.path.parent / "counter.txt"
        body = "exec(\"with io.locked(p):\\n q=p.parent/'counter.txt'\\n " \
               "value=int(q.read_text()) if q.exists() else 0\\n " \
               "import time; time.sleep(0.05)\\n q.write_text(str(value+1))\")"
        children = [self.child(body) for _ in range(4)]
        for child in children:
            stdout, stderr = child.communicate(timeout=60)
            self.assertEqual(child.returncode, 0, stdout + stderr)
        self.assertEqual(counter.read_text(), "4")

    def test_timeout_and_killed_holder_release(self):
        self.create()
        holder = self.child("exec(\"import time\\nwith io.locked(p):\\n print('held', flush=True)\\n time.sleep(30)\")")
        try:
            self.assertEqual(holder.stdout.readline().strip(), "held")
            with self.assertRaisesRegex(self.io.StateError, "state_lock_timeout"):
                with self.io.locked(self.path, timeout=0.1):
                    self.fail("contending writer acquired the lock")
        finally:
            holder.kill()
            holder.communicate(timeout=10)
        self.append()

    def test_mutation_and_io_failures_leave_original_and_release(self):
        self.create()
        before = self.path.read_bytes()
        def boom(state):
            state["history"].append({"round": 99})
            raise RuntimeError("injected mutation failure")
        with self.assertRaises(RuntimeError):
            self.io.update(self.path, boom, mr_iid=1, project_path="a/b")
        for name in ("fsync", "replace"):
            with patch.object(self.io.os, name, side_effect=OSError("injected I/O failure")):
                with self.assertRaises(OSError):
                    self.append()
            self.assertEqual(self.path.read_bytes(), before)
            self.assertEqual(list(self.path.parent.glob("*.tmp")), [])
        self.append()

    def test_binding_and_protected_history_stay_fail_closed(self):
        self.create()
        before = self.path.read_bytes()
        with self.assertRaisesRegex(self.io.StateError, "state_binding_mismatch"):
            self.io.append_event(self.path, {"round": 1}, mr_iid=2, project_path="a/b")
        with self.assertRaisesRegex(self.io.StateError, "state_binding_mismatch"):
            self.io.mark_completed(self.path, mr_iid=1, project_path="a/b", head_sha="b" * 40)
        with self.assertRaisesRegex(self.io.StateError, "protected_history_kind"):
            self.io.append_event(self.path, {"kind": "issue_sync"}, mr_iid=1, project_path="a/b")
        self.assertEqual(self.path.read_bytes(), before)

    @unittest.skipUnless(os.name == "nt", "Windows ACL contract")
    def test_failed_acl_readback_removes_only_new_temporary_file(self):
        import drive_state_windows as windows
        temporary = self.path.parent / "failed.tmp"
        script = windows._ACL_SCRIPT.replace("Write-Output 'PRIVATE'", "throw 'injected readback failure'")
        with patch.object(windows, "_ACL_SCRIPT", script):
            with self.assertRaises(ValueError):
                windows.private_file(temporary, action="new")
        self.assertFalse(temporary.exists())
        temporary.write_text("existing collision")
        with self.assertRaises(ValueError):
            windows.private_file(temporary, action="new")
        self.assertEqual(temporary.read_text(), "existing collision")

    @unittest.skipUnless(os.name == "nt", "Windows ACL contract")
    def test_temporary_file_is_private_before_writer_opens_it(self):
        original = self.io.os.fdopen
        def inspect_before_write(fd, *args, **kwargs):
            try:
                for temporary in self.path.parent.glob("*.tmp"):
                    self.io._check_windows_file(temporary)
            except self.io.StateError:
                os.close(fd)
                self.fail("temporary file exposed inherited ACL before opening the writer")
            return original(fd, *args, **kwargs)
        with patch.object(self.io.os, "fdopen", side_effect=inspect_before_write):
            self.create()

    @unittest.skipUnless(os.name == "nt", "Windows ACL contract")
    def test_existing_shared_state_and_lock_are_rejected(self):
        for target in (self.path, self.io.lock_path(self.path)):
            with self.subTest(target=target.name):
                self.io.lock_path(self.path).unlink(missing_ok=True)
                target.write_text('{}')
                with self.assertRaises(self.io.StateError):
                    self.create()
                self.assertEqual(target.read_text(), '{}')
                target.unlink()

    def test_standalone_entrypoints_help(self):
        for name in sorted(p.name for p in (ROOT / "scripts").glob("*.py")):
            with self.subTest(script=name):
                result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / name), "--help"],
                                        text=True, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_all_local_library_dependencies_import(self):
        for source in LIB.glob("*.py"):
            with self.subTest(module=source.stem):
                importlib.import_module(source.stem)

    def test_standalone_metadata_admits_python310(self):
        for source in (ROOT / "scripts").glob("*.py"):
            with self.subTest(script=source.name):
                text = source.read_text(encoding="utf-8")
                ast.parse(text, filename=str(source), feature_version=(3, 10))
                metadata = text.split("# /// script\n", 1)[1].split("# ///", 1)[0]
                requirement = next(line.split("=", 1)[1].strip().strip('"')
                                   for line in metadata.splitlines()
                                   if line.startswith("# requires-python ="))
                self.assertEqual(requirement, ">=3.10")

    def test_audit_utc_timestamp_formats_and_rejection_boundaries(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        audit = importlib.import_module("validate_drive_audit")
        now = datetime.now(timezone.utc)
        for value in (now.isoformat(), now.isoformat().replace("+00:00", "Z")):
            with self.subTest(accepted=value):
                try:
                    audit.require_recent_utc(value, "audit_time")
                except audit.AuditError as error:
                    self.fail(f"current UTC timestamp rejected: {error}")
        for value in (now.replace(tzinfo=None).isoformat(),
                      (now - timedelta(hours=3)).isoformat().replace("+00:00", "Z"),
                      (now + timedelta(minutes=6)).isoformat().replace("+00:00", "Z")):
            with self.subTest(rejected=value):
                with self.assertRaises(audit.AuditError):
                    audit.require_recent_utc(value, "audit_time")

    def test_staging_acceptance_utc_formats_preserve_ordering_checks(self):
        from release_parity_branch import validate_acceptance_note
        from release_parity_core import InputError
        sha = "a" * 40
        scope = dict(note_id=1, verification_mr_iid=2, merge_sha=sha, pipeline_id=3,
                     pipeline_url="https://gitlab.example/a/b/-/pipelines/3", merger_id=4)
        note = {"id": 1, "noteable_iid": 2, "system": False, "author": {"id": 4},
                "body": f"<!-- staging-acceptance:PASS:v1:2:{sha}:3 -->\n验收通过：\n{scope['pipeline_url']}"}
        for suffix in ("Z", "+00:00"):
            with self.subTest(suffix=suffix):
                try:
                    result = validate_acceptance_note(
                        {**note, "created_at": "2026-10-08T02:00:00" + suffix},
                        merged_at="2026-10-08T01:00:00" + suffix, **scope)
                except InputError as error:
                    self.fail(f"valid UTC staging acceptance rejected: {error}")
                self.assertIn("note_body_sha256", result)
        for accepted, merged in (("2026-10-08T02:00:00", "2026-10-08T01:00:00Z"),
                                 ("2026-10-08T02:00:00Z", "2026-10-08T01:00:00"),
                                 ("2026-10-08T00:00:00Z", "2026-10-08T01:00:00Z")):
            with self.subTest(accepted=accepted, merged=merged):
                with self.assertRaises(InputError):
                    validate_acceptance_note({**note, "created_at": accepted}, merged_at=merged, **scope)


if __name__ == "__main__":
    unittest.main()
