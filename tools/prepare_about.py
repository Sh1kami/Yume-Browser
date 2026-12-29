#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Optional Stage 4: exact Stage 3 source+assets plus source-dev About support.

No network, update checks, GitHub actions, installer, browser/profile access
or external submission. Uses the unchanged exact Stage 2 and 3 verifiers;
all four text patches and both binary additions are checked/applied together
on a disposable pristine pinned checkout.
"""
from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
from prepare_overlay import (
    ROOT, PIN, FilePlan, Refused, digest, safe_path, json_bytes, exact_keys,
    hex_string, require,
)
from prepare_wallpapers import load_wallpaper_plan, prepare_combined, verify_dist

STAGE3_SHA = "36e9b9646fbdc98f900b2e0e88b545c7c5e6313ad5972bb3713259dbb0bf30b5"
PATCH = "native/patches/0004-yume-source-dev-about-support.patch"
PLAN = "native/about-overlay.json"
BASE_PATHS = (
    ("browser/base/content/aboutDialog.xhtml", "6effd7760903c22d92248db48c02c843b2497b4f"),
    ("browser/base/content/aboutDialog.js", "9ce7aa058ce2156bcb213984416282da05d7e69b"),
    ("browser/locales/en-US/browser/aboutDialog.ftl", "1b30273aa05fec52d98276ee70ad43be63f985b0"),
)


def load_about_plan(root=ROOT):
    root = Path(root).resolve(strict=True)
    base, assets = load_wallpaper_plan(root)
    require(digest(safe_path(root, "native/wallpaper-overlay.json").read_bytes()) == STAGE3_SHA,
            "Stage 3 plan must remain exact")
    p = json_bytes(safe_path(root, PLAN).read_bytes())
    exact_keys(p, ("format", "upstreamCommit", "upstreamTree", "stage3PlanSha256", "patch",
                   "patchSha256", "files"), "About overlay")
    require(type(p["format"]) is int and p["format"] == 1, "wrong About overlay format")
    require((p["upstreamCommit"], p["upstreamTree"], p["stage3PlanSha256"]) ==
            (PIN[0], PIN[1], STAGE3_SHA), "About overlay pin mismatch")
    require(p["patch"] == PATCH, "unexpected About patch")
    patch = safe_path(root, PATCH)
    require(digest(patch.read_bytes()) == p["patchSha256"], "About patch digest mismatch")
    require(isinstance(p["files"], list) and len(p["files"]) == len(BASE_PATHS), "wrong About file set")
    files = []
    for row, pin in zip(p["files"], BASE_PATHS):
        exact_keys(row, ("path", "baseBlobSha1", "patchedBlobSha1", "patchedSha256"), "About file")
        require((row["path"], row["baseBlobSha1"]) == pin, "unreviewed About path or base")
        require(hex_string(row["patchedBlobSha1"],40) and hex_string(row["patchedSha256"],64),
                "invalid About output digest")
        files.append(FilePlan(row["path"],row["baseBlobSha1"],row["patchedBlobSha1"],row["patchedSha256"]))
    combined = replace(base, patches=(*base.patches, patch), files=(*base.files, *files))
    require(len({f.path for f in combined.files}) == len(combined.files) == 14,
            "overlapping or missing reviewed Stage 4 paths")
    require(len(combined.patches) == 4, "wrong patch series")
    return combined, assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "apply"):
        sub = commands.add_parser(name)
        sub.add_argument("--checkout", type=Path, required=True)
        if name == "apply":
            sub.add_argument("--confirm-source-dev-only", action="store_true", required=True)
    sub = commands.add_parser("verify-dist", help="check only the two local packaged art files")
    sub.add_argument("--dist-bin", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan, assets = load_about_plan()
        if args.command == "verify-dist":
            result = verify_dist(args.dist_bin, assets)
        else:
            require(not args.checkout.is_symlink(), "checkout root link not allowed")
            result = prepare_combined(args.checkout, plan, assets, apply=args.command == "apply")
        print(json.dumps(result, indent=2))
        return 0
    except (Refused, OSError, UnicodeError) as exc:
        print("Yume Stage 4 refused:", exc if isinstance(exc, Refused) else type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
