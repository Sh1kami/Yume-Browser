#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Optional Stage 3: exact three-patch source overlay plus local wallpaper files.

Uses the unchanged Stage 2 pin/preflight and output verification. Git creates
binary-addition patches from two exact, bounded, verified local WebPs in an
isolated temporary directory. All three source patches and both binary assets
are checked/applied together. No downloads, build, install, profile writes,
browser launch, network, updater or changes to Firefox preferences.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sys
import tempfile

from prepare_overlay import (
    ROOT, PIN, Overlay, FilePlan, Refused, blob, check_checkout, digest,
    exact_keys, git, hex_string, json_bytes, load_plan, require, safe_path,
    verify_applied,
)

CATALOG = "design/wallpapers/catalog.json"
PATCH = "native/patches/0003-yume-local-wallpaper-resources.patch"
PLAN = "native/wallpaper-overlay.json"
APP_PATH = "browser/app/moz.build"
ASSETS = (
    ("sunset", "sunset.webp", "yume-sunset.webp", 195032,
     "0b61feab6792274483d1cd7a8e94b1b6a0ca5b668308f96cc344292e3fb8ee65",
     "276dd09ef13bdb090af2cecaec7fcccbe5d339f1"),
    ("rain", "rain.webp", "yume-rain.webp", 231666,
     "76b82ca2ccbb37ef135a8e5a39792ed13ed251a889bf42798ec0c0bd2ae5c117",
     "f6084b587ffd3fcc7675d0f792b031ea4e0f6e86"),
)
DIMENSIONS = (1672, 941)
STAGE2_SHA = "46657de2cc2c68f86e4b06b718644b7ba7f5dc0f320637830d4d700a5c365480"
BASE_APP_BLOB = "e0bcda1e3e374dd5861cdb7e2f4530b8b6f2858e"


@dataclass(frozen=True)
class ImageAsset:
    id: str
    source: Path
    native_name: str
    bytes: int
    sha256: str
    git_blob: str

    @property
    def native_path(self):
        return "browser/app/" + self.native_name


def validate_static_webp(data):
    """Strict header check for this two-file *single VP8* pack only.

    A header is not a decoder or validation for untrusted wallpaper packages.
    Exact immutable byte/blob hashes and previously inspected original art are
    still required, and native decoder QA is a release gate.
    """
    require(len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
            "not a RIFF WebP")
    require(int.from_bytes(data[4:8], "little") + 8 == len(data),
            "WebP length mismatch")
    require(data[12:16] == b"VP8 ", "only the pinned single static VP8 chunk is supported")
    length = int.from_bytes(data[16:20], "little")
    require(length >= 10 and 20 + length + (length & 1) == len(data),
            "unexpected WebP chunks or length")
    require(data[20] & 1 == 0 and data[23:26] == b"\x9d\x01\x2a",
            "not a VP8 keyframe")
    dims = (int.from_bytes(data[26:28], "little") & 0x3fff,
            int.from_bytes(data[28:30], "little") & 0x3fff)
    require(dims == DIMENSIONS, "wallpaper dimensions mismatch")
    return dims


def asset_bytes(asset, path=None):
    location = path if path is not None else asset.source
    require(location.stat().st_size == asset.bytes, "wallpaper size mismatch: " + asset.id)
    data = location.read_bytes()
    require(digest(data) == asset.sha256 and blob(data) == asset.git_blob,
            "wallpaper digest mismatch: " + asset.id)
    validate_static_webp(data)
    return data


def load_wallpaper_plan(root=ROOT):
    root = Path(root).resolve(strict=True)
    base = load_plan(root)
    stage2 = safe_path(root, "native/overlay-plan.json")
    require(digest(stage2.read_bytes()) == STAGE2_SHA, "Stage 2 plan must remain exact")
    p = json_bytes(safe_path(root, PLAN).read_bytes())
    exact_keys(p, ("format", "upstreamCommit", "upstreamTree", "stage2PlanSha256",
                   "patch", "patchSha256", "catalog", "catalogSha256", "files"), "wallpaper overlay")
    require(type(p["format"]) is int and p["format"] == 1, "wrong wallpaper overlay format")
    require((p["upstreamCommit"], p["upstreamTree"], p["stage2PlanSha256"]) ==
            (PIN[0], PIN[1], STAGE2_SHA), "wallpaper overlay pin mismatch")
    require(p["patch"] == PATCH and p["catalog"] == CATALOG, "unexpected patch or catalog")
    patch = safe_path(root, PATCH)
    require(digest(patch.read_bytes()) == p["patchSha256"], "wallpaper text patch digest mismatch")
    raw_catalog = safe_path(root, CATALOG).read_bytes()
    require(digest(raw_catalog) == p["catalogSha256"], "wallpaper catalog digest mismatch")
    catalog = json_bytes(raw_catalog)
    exact_keys(catalog, ("format", "scenes"), "catalog")
    require(type(catalog["format"]) is int and catalog["format"] == 1, "catalog version mismatch")
    require(isinstance(catalog["scenes"], list) and len(catalog["scenes"]) == len(ASSETS),
            "only the two reviewed wallpapers are supported")
    assets = []
    for item, pin in zip(catalog["scenes"], ASSETS):
        exact_keys(item, ("id", "label", "file", "nativeFile", "mime", "bytes", "sha256",
                          "gitBlobSha1", "width", "height", "animated", "sourcePngSha256"), "asset")
        require((item["id"], item["file"], item["nativeFile"], item["bytes"],
                 item["sha256"], item["gitBlobSha1"]) == pin, "unreviewed asset pin")
        require(item["mime"] == "image/webp" and item["animated"] is False and
                (item["width"], item["height"]) == DIMENSIONS and
                hex_string(item["sourcePngSha256"], 64), "invalid asset metadata")
        require(isinstance(item["label"], str) and 0 < len(item["label"]) <= 80, "invalid asset label")
        id_, filename, name, length, sha, oid = pin
        asset = ImageAsset(id_, safe_path(root, "design/wallpapers/" + filename), name, length, sha, oid)
        asset_bytes(asset)
        assets.append(asset)
    require(isinstance(p["files"], list) and len(p["files"]) == 3, "wrong Stage 3 file set")
    files = []
    for i, row in enumerate(p["files"]):
        exact_keys(row, ("path", "baseBlobSha1", "patchedBlobSha1", "patchedSha256"), "file")
        require(hex_string(row["patchedBlobSha1"], 40) and hex_string(row["patchedSha256"], 64),
                "invalid output digest")
        if i == 0:
            require(row["path"] == APP_PATH and row["baseBlobSha1"] == BASE_APP_BLOB,
                    "wrong native packaging source file")
        else:
            a = assets[i - 1]
            require((row["path"], row["baseBlobSha1"], row["patchedBlobSha1"], row["patchedSha256"]) ==
                    (a.native_path, None, a.git_blob, a.sha256), "wrong binary output file")
        files.append(FilePlan(row["path"], row["baseBlobSha1"], row["patchedBlobSha1"], row["patchedSha256"]))
    combined = replace(base, patches=(*base.patches, patch), files=(*base.files, *files))
    require(len({f.path for f in combined.files}) == len(combined.files) == 11,
            "overlapping Stage 2/3 paths")
    return combined, tuple(assets)


def create_binary_patch(directory, assets):
    """Use Git's own binary-patch encoder, only on disposable exact files."""
    output = []
    for asset in assets:
        target = directory / asset.native_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(asset_bytes(asset))
        target.chmod(0o644)
        part = git(directory, "diff", "--no-index", "--binary", "--full-index",
                   "--no-ext-diff", "--no-textconv", "--no-renames",
                   "--src-prefix=a/", "--dst-prefix=b/", "--", "/dev/null", asset.native_path,
                   allowed=(1,))
        prefix = (
            f"diff --git a/{asset.native_path} b/{asset.native_path}\n"
            f"new file mode 100644\nindex {'0' * 40}..{asset.git_blob}\nGIT binary patch\n"
        ).encode()
        require(part.startswith(prefix), "Git produced an unexpected binary patch header")
        output.append(part)
    patch = directory / "wallpapers.binary.patch"
    patch.write_bytes(b"".join(output))
    return patch


def check_patch_path_kinds(repo, patches, files, assets):
    result = git(repo, "apply", "--numstat", "-z", *patches)
    expected = {f.path for f in files}
    binary = {a.native_path for a in assets}
    seen = set()
    for line in result.split(b"\0"):
        if not line:
            continue
        cols = line.split(b"\t", 2)
        require(len(cols) == 3 and cols[2], "unexpected Stage 3 patch entry")
        path = cols[2].decode("utf8")
        require(path in expected and path not in seen, "unexpected or repeated Stage 3 patch path")
        if path in binary:
            require(cols[:2] == [b"-", b"-"], "reviewed binary path is not a binary patch")
        else:
            require(cols[0].isdigit() and cols[1].isdigit(), "unreviewed binary/rename")
        seen.add(path)
    require(seen == expected, "missing reviewed Stage 3 path")


def prepare_combined(repo, plan, assets, *, apply=False):
    repo = Path(repo).resolve(strict=True)
    # Existing Stage 2 exact clean HEAD/tree/version and base file checks.
    check_checkout(repo, plan)
    with tempfile.TemporaryDirectory(prefix="yume-wallpaper-patch-") as tmp:
        directory = Path(tmp)
        binary_patch = create_binary_patch(directory, assets)
        patches = (*plan.patches, binary_patch)
        check_patch_path_kinds(repo, patches, plan.files, assets)
        git(repo, "apply", "--check", "--index", "--whitespace=error-all", *patches)
        if apply:
            # One Git apply invocation for all text and binary patches. No
            # three-way, force, partial apply, arbitrary path, or reset fallback.
            git(repo, "apply", "--index", "--whitespace=error-all", *patches)
            verify_applied(repo, plan)
    return {"result": "applied-and-verified" if apply else "preflight-ok",
            "upstreamCommit": plan.commit, "upstreamTree": plan.tree,
            "textPatches": len(plan.patches), "binaryAssets": len(assets),
            "changedPaths": len(plan.files), "nativeBuild": False,
            "nativeRuntime": False, "releaseReady": False}


def verify_dist(dist, assets):
    dist = Path(dist)
    require(dist.is_dir() and not dist.is_symlink(), "explicit dist/bin directory required")
    dist = dist.resolve(strict=True)
    for asset in assets:
        path = safe_path(dist, "yume/wallpapers/" + asset.native_name)
        asset_bytes(asset, path)
    return {"result": "packaged-assets-match", "binaryAssets": len(assets),
            "nativeRuntime": False, "releaseReady": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "apply"):
        sub = commands.add_parser(name)
        sub.add_argument("--checkout", type=Path, required=True)
        if name == "apply":
            sub.add_argument("--confirm-source-dev-only", action="store_true", required=True)
    sub = commands.add_parser("verify-dist", help="only verify local built resource files, not runtime")
    sub.add_argument("--dist-bin", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan, assets = load_wallpaper_plan()
        if args.command == "verify-dist":
            result = verify_dist(args.dist_bin, assets)
        else:
            require(not args.checkout.is_symlink(), "checkout root link not allowed")
            result = prepare_combined(args.checkout, plan, assets, apply=args.command == "apply")
        print(json.dumps(result, indent=2))
        return 0
    except (Refused, OSError, UnicodeError) as exc:
        print("Yume Stage 3 refused:", exc if isinstance(exc, Refused) else type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
