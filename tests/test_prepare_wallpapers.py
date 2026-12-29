# SPDX-License-Identifier: MPL-2.0
"""Synthetic Git/asset fixtures; no native Gecko build or runtime."""
from pathlib import Path
import dataclasses
import difflib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from prepare_overlay import FilePlan, Overlay, Refused, blob, digest
from prepare_wallpapers import (
    ASSETS, DIMENSIONS, asset_bytes, create_binary_patch, load_wallpaper_plan,
    prepare_combined, validate_static_webp, verify_dist,
)


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *map(str,args)],
                          check=True,capture_output=True,text=True).stdout.strip()


class WallpaperOverlayTests(unittest.TestCase):
    def test_real_plan_pins_assets_and_unchanged_stage2(self):
        plan, assets = load_wallpaper_plan()
        self.assertEqual((len(plan.files),len(plan.patches),len(assets)),(11,3,2))
        for asset,pin in zip(assets,ASSETS):
            self.assertEqual(asset.sha256,pin[4])
            self.assertEqual(asset.git_blob,pin[5])
            self.assertEqual(validate_static_webp(asset_bytes(asset)),DIMENSIONS)

    def test_tampered_art_and_illegal_webp_headers_rejected(self):
        plan, assets = load_wallpaper_plan()
        approved = asset_bytes(assets[0])
        for invalid in (b"bad",approved[:100],approved[:12]+b"ANIM"+approved[16:],
                        approved[:26]+b"\x01\x00"+approved[28:]):
            with self.assertRaises(Refused):
                validate_static_webp(invalid)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.webp";changed=bytearray(approved);changed[-1]^=1
            p.write_bytes(changed)
            with self.assertRaisesRegex(Refused,"digest mismatch"):
                asset_bytes(assets[0],p)

    def test_dedicated_source_checkout_applies_text_and_exact_binary_together(self):
        real,assets=load_wallpaper_plan()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repo=root/"checkout";(repo/"browser/app").mkdir(parents=True)
            (repo/"browser/config").mkdir()
            (repo/"browser/config/version.txt").write_bytes(b"162.0.2\n")
            old=b"# Synthetic file; NOT Mozilla source.\n";new=old+b"# Local asset pack.\n"
            dest=repo/"browser/app/moz.build";dest.write_bytes(old)
            git(repo,"init","-q");git(repo,"config","user.name","Synthetic Yume tests")
            git(repo,"config","user.email","synthetic@example.invalid");git(repo,"config","core.autocrlf","false")
            git(repo,"add",".");git(repo,"commit","-qm","Synthetic fixture")
            commit=git(repo,"rev-parse","HEAD");tree=git(repo,"rev-parse","HEAD^{tree}")
            name="browser/app/moz.build";patch=root/"text.patch"
            patch.write_text(f"diff --git a/{name} b/{name}\nindex {blob(old)}..{blob(new)} 100644\n"
                             +"".join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),f"a/{name}",f"b/{name}")),
                             encoding="utf8",newline="\n")
            files=(FilePlan(name,blob(old),blob(new),digest(new)),
                   *(FilePlan(a.native_path,None,a.git_blob,a.sha256) for a in assets))
            fixture=Overlay(commit,tree,"162.0.2",(patch,),files,real.mozconfig)
            result=prepare_combined(repo,fixture,assets)
            self.assertEqual(result["result"],"preflight-ok")
            self.assertEqual(git(repo,"status","--porcelain"),"")
            self.assertFalse((repo/assets[0].native_path).exists())
            # Production CLI still insists on the real pinned upstream tree.
            command=[sys.executable,str(ROOT/"tools/prepare_wallpapers.py"),"check","--checkout",str(repo)]
            bad=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertIn("HEAD/tree differs",bad.stderr)
            result=prepare_combined(repo,fixture,assets,apply=True)
            self.assertEqual(result["result"],"applied-and-verified")
            self.assertFalse(result["nativeBuild"])
            self.assertEqual(dest.read_bytes(),new)
            for asset in assets:
                self.assertEqual((repo/asset.native_path).read_bytes(),asset_bytes(asset))
            self.assertEqual(git(repo,"rev-parse","HEAD"),commit)
            with self.assertRaisesRegex(Refused,"clean"):
                prepare_combined(repo,fixture,assets)

    def test_dist_verify_is_read_only_and_refuses_mismatch(self):
        _,assets=load_wallpaper_plan()
        with tempfile.TemporaryDirectory() as tmp:
            dist=Path(tmp);p=dist/"yume/wallpapers";p.mkdir(parents=True)
            for a in assets:
                shutil.copyfile(a.source,p/a.native_name)
            report=verify_dist(dist,assets)
            self.assertEqual(report["result"],"packaged-assets-match")
            self.assertFalse(report["nativeRuntime"])
            (p/assets[1].native_name).write_bytes(b"invalid")
            with self.assertRaises(Refused):
                verify_dist(dist,assets)

    def test_production_cli_requires_explicit_apply_confirmation(self):
        r=subprocess.run([sys.executable,str(ROOT/"tools/prepare_wallpapers.py"),"apply","--checkout",str(ROOT)],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,2);self.assertIn("--confirm-source-dev-only",r.stderr)


if __name__=="__main__":
    unittest.main()
