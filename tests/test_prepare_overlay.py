# SPDX-License-Identifier: MPL-2.0
"""Synthetic Git and configuration fixtures, not a native Firefox test."""
import difflib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from prepare_overlay import (  # noqa: E402
    ROOT as SOURCE, PIN, EXPECTED_CONFIG, MUST_ENABLE, MUST_NOT_ENABLE,
    Refused, FilePlan, Overlay, blob, digest, load_plan, prepare,
    json_bytes, safe_path, verify_config,
)


def run(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          check=True, capture_output=True, text=True).stdout.strip()


class Fixture:
    def __init__(self, location):
        self.repo = location / "checkout"
        self.repo.mkdir()
        run(self.repo, "init", "-q")
        run(self.repo, "config", "user.name", "Synthetic Yume test")
        run(self.repo, "config", "user.email", "synthetic@example.invalid")
        run(self.repo, "config", "core.autocrlf", "false")
        (self.repo / "browser/config").mkdir(parents=True)
        (self.repo / "browser/config/version.txt").write_bytes(b"162.0.2\n")
        (self.repo / "browser/style.css").write_bytes(b"body { color: black; }\n")
        (self.repo / ".gitignore").write_bytes(b"ignored/\n")
        run(self.repo, "add", ".")
        run(self.repo, "commit", "-qm", "synthetic fixture, not Mozilla")
        commit = run(self.repo, "rev-parse", "HEAD")
        tree = run(self.repo, "rev-parse", "HEAD^{tree}")
        old, new = b"body { color: black; }\n", b"body { color: white; }\n"
        path = "browser/style.css"
        self.patch = location / "fixture.patch"
        self.patch.write_text(f"diff --git a/{path} b/{path}\nindex {blob(old)}..{blob(new)} 100644\n"
                              + "".join(difflib.unified_diff(old.decode().splitlines(True),
                                                             new.decode().splitlines(True),
                                                             f"a/{path}", f"b/{path}")),
                              encoding="utf8", newline="\n")
        self.plan = Overlay(commit, tree, "162.0.2", (self.patch,),
                            (FilePlan(path, blob(old), blob(new), digest(new)),),
                            location / "unused")
        self.old, self.new = old, new
        self.target = self.repo / path


class OverlayTests(unittest.TestCase):
    def test_real_plan_digests(self):
        plan = load_plan()
        self.assertEqual((plan.commit, plan.tree, plan.version), PIN)
        self.assertEqual(len(plan.files), 8)
        self.assertEqual(len(plan.patches), 2)
        self.assertIn("--disable-updater", plan.mozconfig.read_text())
        self.assertIn("--enable-sandbox", plan.mozconfig.read_text())
        self.assertIn("MOZ_REQUIRE_SIGNING=1", plan.mozconfig.read_text())

    def test_tampered_patch_and_duplicate_json_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "scaffold"
            shutil.copytree(SOURCE / "native", root / "native")
            shutil.copy2(SOURCE / "upstream-lock.json", root / "upstream-lock.json")
            p = root / "native/patches/0002-yume-source-dev-identity.patch"
            p.write_bytes(p.read_bytes() + b"\n")
            with self.assertRaisesRegex(Refused, "patch hash mismatch"):
                load_plan(root)
        with self.assertRaisesRegex(Refused, "duplicate JSON"):
            json_bytes(b'{"a":1,"a":2}')

    def test_exact_fixture_check_no_mutation_and_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            check = prepare(f.repo, f.plan)
            self.assertEqual(check["result"], "preflight-ok")
            self.assertEqual(f.target.read_bytes(), f.old)
            self.assertEqual(run(f.repo, "status", "--porcelain"), "")
            done = prepare(f.repo, f.plan, apply=True)
            self.assertEqual(done["result"], "applied-and-verified")
            self.assertFalse(done["nativeBuild"])
            self.assertEqual(f.target.read_bytes(), f.new)
            self.assertEqual(run(f.repo, "diff", "--cached", "--name-only"), "browser/style.css")
            self.assertEqual(run(f.repo, "rev-parse", "HEAD"), f.plan.commit)
            with self.assertRaisesRegex(Refused, "clean"):
                prepare(f.repo, f.plan)

    def test_production_cli_rejects_synthetic_pin_without_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            r = subprocess.run([sys.executable, str(ROOT / "tools/prepare_overlay.py"), "check",
                                "--checkout", str(f.repo)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("HEAD/tree differs", r.stderr)
            self.assertEqual(run(f.repo, "status", "--porcelain"), "")
            self.assertEqual(f.target.read_bytes(), f.old)

    def test_dirty_and_ignored_files_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            (f.repo / "ignored").mkdir()
            (f.repo / "ignored/mozconfig").write_text("should not be ignored")
            with self.assertRaisesRegex(Refused, "clean"):
                prepare(f.repo, f.plan)
            shutil.rmtree(f.repo / "ignored")
            f.target.write_bytes(b"unreviewed local change")
            with self.assertRaisesRegex(Refused, "clean"):
                prepare(f.repo, f.plan)
            self.assertEqual(f.target.read_bytes(), b"unreviewed local change")

    def test_patch_path_not_in_reviewed_manifest_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            old, new = b"ignored/\n", b"other/\n"
            path = ".gitignore"
            f.patch.write_text(f"diff --git a/{path} b/{path}\nindex {blob(old)}..{blob(new)} 100644\n"
                               + "".join(difflib.unified_diff(old.decode().splitlines(True),
                                                              new.decode().splitlines(True),
                                                              f"a/{path}", f"b/{path}")),
                               encoding="utf8", newline="\n")
            with self.assertRaisesRegex(Refused, "patch paths differ"):
                prepare(f.repo, f.plan, apply=True)
            self.assertEqual(run(f.repo, "status", "--porcelain"), "")
            self.assertEqual((f.repo / path).read_bytes(), old)

    def test_wrong_path_index_and_config_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            # An otherwise valid Git patch cannot target an unlisted path.
            original = f.plan.files[0]
            mismatch = Overlay(f.plan.commit, f.plan.tree, f.plan.version, f.plan.patches,
                               (FilePlan(original.path, original.base, original.patched, "0" * 64),), f.plan.mozconfig)
            from prepare_overlay import verify_applied
            prepare(f.repo, f.plan, apply=True)
            with self.assertRaisesRegex(Refused, "post-apply hash"):
                verify_applied(f.repo, mismatch)
        with tempfile.TemporaryDirectory() as tmp:
            f = Fixture(Path(tmp))
            run(f.repo, "config", "filter.synthetic.clean", "cat")
            with self.assertRaisesRegex(Refused, "unsupported local Git"):
                prepare(f.repo, f.plan)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            with self.assertRaisesRegex(Refused, "unsafe relative path"):
                safe_path(path, "../escape", new=True)
            # Explicit symlink rejection; conditional on OS capability.
            (path / "target").write_text("fixture")
            try:
                (path / "link").symlink_to(path / "target")
            except (OSError, NotImplementedError):
                return
            with self.assertRaisesRegex(Refused, "link/reparse"):
                safe_path(path, "link")

    def test_index_flags_that_hide_local_changes_are_refused(self):
        for flag in ("--assume-unchanged", "--skip-worktree"):
            with self.subTest(flag=flag), tempfile.TemporaryDirectory() as tmp:
                f = Fixture(Path(tmp))
                run(f.repo, "update-index", flag, "browser/style.css")
                with self.assertRaisesRegex(Refused, "index entry"):
                    prepare(f.repo, f.plan)
                self.assertEqual(f.target.read_bytes(), f.old)

    def test_missing_apply_confirmation(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools/prepare_overlay.py"), "apply",
                            "--checkout", str(ROOT)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--confirm-source-dev-only", r.stderr)


class ConfigureEvidenceTests(unittest.TestCase):
    def example(self):
        return {"substs": dict(EXPECTED_CONFIG, **{k: True for k in MUST_ENABLE}),
                "defines": {k: 1 for k in MUST_ENABLE}}

    def check(self, obj):
        return verify_config(json.dumps(obj).encode())

    def test_valid_contract_does_not_claim_runtime_or_release(self):
        report = self.check(self.example())
        self.assertEqual(report["result"], "configure-values-match-dev-contract")
        self.assertIs(report["nativeRuntime"], False)
        self.assertIs(report["releaseReady"], False)

    def test_bad_identity_and_missing_security_refused(self):
        for name in EXPECTED_CONFIG:
            with self.subTest(name=name):
                obj = self.example()
                obj["substs"][name] = "Mozilla/Firefox"
                with self.assertRaisesRegex(Refused, "identity mismatch"):
                    self.check(obj)
        for name in MUST_ENABLE:
            for section in ("defines", "substs"):
                with self.subTest(flag=name, section=section):
                    obj = self.example()
                    obj[section][name] = False
                    with self.assertRaisesRegex(Refused, "security flag"):
                        self.check(obj)

    def test_forbidden_updaters_official_and_unsigned_flags_in_both_maps(self):
        for name in MUST_NOT_ENABLE:
            for section in ("defines", "substs"):
                with self.subTest(flag=name, section=section):
                    obj = self.example()
                    obj[section][name] = "1"
                    with self.assertRaisesRegex(Refused, "forbidden"):
                        self.check(obj)
        obj = self.example()
        obj["substs"]["MOZ_UPDATER"] = "false"
        with self.assertRaisesRegex(Refused, "forbidden"):
            self.check(obj)


if __name__ == "__main__":
    unittest.main()
