#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Offline source preflight/apply for the exact Yume development overlay.

No checkout/download/build/install/browser launch, config execution, network,
profile migration, updater or release operations. Use only a disposable source
checkout. A synthetic test repository is deliberately not accepted by the CLI.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PIN = (
    "240969af5975604545e2a230c17bcb3868808f45",
    "3dbfa9cc645e6f7b76c5c32677b0ea838a96f5c0",
    "162.0.2",
)
SERIES = (
    (
        "native/patches/0001-yume-native-chrome-palette.patch",
        "native/patch-manifest.json",
        frozenset((
            "browser/app/profile/firefox.js",
            "browser/themes/windows/browser.css",
            "browser/themes/windows/jar.mn",
            "browser/themes/windows/yume-chrome.css",
        )),
    ),
    (
        "native/patches/0002-yume-source-dev-identity.patch",
        "native/dev-identity-patch-manifest.json",
        frozenset((
            "browser/moz.configure",
            "browser/branding/unofficial/configure.sh",
            "browser/branding/unofficial/locales/en-US/brand.ftl",
            "browser/branding/unofficial/locales/en-US/brand.properties",
        )),
    ),
)
MOZCONFIG = "native/config/dev-win64.mozconfig"


class Refused(RuntimeError):
    """Source/config preflight did not establish the required condition."""


def require(condition, message):
    if not condition:
        raise Refused(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def unique_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON field")
        value[key] = item
    return value


def reject_json_constant(_):
    raise Refused("not valid JSON constant")


def json_bytes(data, limit=256 * 1024):
    require(len(data) <= limit, "JSON too large")
    try:
        value = json.loads(data, object_pairs_hook=unique_pairs, parse_constant=reject_json_constant)
    except (ValueError, UnicodeError) as exc:
        raise Refused("invalid JSON") from exc
    require(isinstance(value, dict), "JSON object required")
    return value


def exact_keys(value, names, label):
    require(isinstance(value, dict) and set(value) == set(names), label + ": unexpected fields")


def hex_string(value, size):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{" + str(size) + "}", value))


def safe_path(root, name, *, new=False):
    require(isinstance(name, str) and not re.search(r"[^A-Za-z0-9_./-]", name),
            "invalid relative path")
    parts = PurePosixPath(name).parts
    require(parts and not name.startswith("/") and not any(p in ("..", ".") for p in name.split("/"))
            and PurePosixPath(name).as_posix() == name, "unsafe relative path")
    result = root
    for index, part in enumerate(parts):
        result = result / part
        try:
            info = result.lstat()
        except FileNotFoundError:
            require(new and index == len(parts) - 1, "missing path: " + name)
            return result
        require(not stat.S_ISLNK(info.st_mode)
                and not (getattr(info, "st_file_attributes", 0) & 0x400),
                "link/reparse path refused: " + name)
        require(stat.S_ISDIR(info.st_mode) if index < len(parts) - 1
                else stat.S_ISREG(info.st_mode), "unexpected file kind: " + name)
    return result


@dataclass(frozen=True)
class FilePlan:
    path: str
    base: str | None
    patched: str
    sha256: str


@dataclass(frozen=True)
class Overlay:
    commit: str
    tree: str
    version: str
    patches: tuple[Path, ...]
    files: tuple[FilePlan, ...]
    mozconfig: Path


def load_plan(root=ROOT):
    root = Path(root).resolve(strict=True)
    p = json_bytes(safe_path(root, "native/overlay-plan.json").read_bytes())
    exact_keys(p, ("format", "upstreamCommit", "upstreamTree", "upstreamVersion", "purpose",
                   "patches", "mozconfig", "mozconfigSha256"), "overlay plan")
    require(type(p["format"]) is int and p["format"] == 1, "wrong format")
    require((p["upstreamCommit"], p["upstreamTree"], p["upstreamVersion"]) == PIN,
            "wrong pinned source")
    lock = json_bytes(safe_path(root, "upstream-lock.json").read_bytes())
    require((lock.get("commit"), lock.get("tree"), lock.get("version")) == PIN,
            "pin mismatch with upstream lock")
    require(isinstance(p["patches"], list) and len(p["patches"]) == len(SERIES),
            "wrong patch series")
    patches = []
    files = []
    for row, (patch_name, manifest_name, paths) in zip(p["patches"], SERIES):
        exact_keys(row, ("patch", "manifest", "patchSha256", "manifestSha256"), "patch row")
        require((row["patch"], row["manifest"]) == (patch_name, manifest_name), "unexpected patch")
        patch = safe_path(root, patch_name)
        manifest = safe_path(root, manifest_name).read_bytes()
        require(digest(patch.read_bytes()) == row["patchSha256"], "patch hash mismatch")
        require(digest(manifest) == row["manifestSha256"], "manifest hash mismatch")
        j = json_bytes(manifest)
        exact_keys(j, ("upstreamCommit", "upstreamTree", "patchSha256", "files", "verified"), "manifest")
        require((j["upstreamCommit"], j["upstreamTree"], j["patchSha256"]) ==
                (PIN[0], PIN[1], row["patchSha256"]), "patch manifest pin/hash mismatch")
        require(isinstance(j["files"], list) and len(j["files"]) == len(paths), "wrong paths")
        seen = set()
        for f in j["files"]:
            exact_keys(f, ("path", "baseBlobSha1", "patchedBlobSha1", "patchedSha256"), "file")
            name = f["path"]
            require(isinstance(name, str) and name in paths and name not in seen, "unexpected/repeated patch path")
            seen.add(name)
            base = f["baseBlobSha1"]
            require((base is None) == (name == "browser/themes/windows/yume-chrome.css"),
                    "unexpected new file")
            require(base is None or hex_string(base, 40), "invalid base blob")
            require(hex_string(f["patchedBlobSha1"], 40) and hex_string(f["patchedSha256"], 64),
                    "invalid patched digest")
            files.append(FilePlan(name, base, f["patchedBlobSha1"], f["patchedSha256"]))
        patches.append(patch)
    require(len({f.path for f in files}) == len(files), "overlapping patch set")
    require(p["mozconfig"] == MOZCONFIG, "unexpected mozconfig")
    mozconfig = safe_path(root, MOZCONFIG)
    require(digest(mozconfig.read_bytes()) == p["mozconfigSha256"], "mozconfig digest mismatch")
    return Overlay(*PIN, tuple(patches), tuple(files), mozconfig)


def git(repo, *args, allowed=(0,)):
    # Don't inherit caller Git redirects, system/global config or optional
    # index writes. Caller must use a new standalone checkout, not a worktree
    # or a repository with special filters/hooks. No shell or external Git
    # network/credential invocation is needed.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
    try:
        p = subprocess.run(
            ["git", "--no-pager", "-C", str(repo), "-c", "core.fsmonitor=false",
             "-c", "core.autocrlf=false", "-c", "core.safecrlf=true", *map(str, args)],
            env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False, timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused("local Git unavailable or timed out") from exc
    if p.returncode not in allowed:
        # Don't expose arbitrary local paths, config or environment values.
        raise Refused("Git rejected " + str(args[0]) + " (code " + str(p.returncode) + ")")
    return p.stdout


def check_checkout(repo, plan):
    require(repo.is_dir() and not repo.is_symlink(), "standalone checkout directory required")
    gitdir = repo / ".git"
    require(gitdir.is_dir() and not gitdir.is_symlink()
            and not (getattr(gitdir.lstat(), "st_file_attributes", 0) & 0x400),
            "standalone .git directory required (no linked worktree)")
    for special in ("commondir", "config.worktree", "info/attributes", "objects/info/alternates"):
        require(not (gitdir / special).exists() and not (gitdir / special).is_symlink(),
                "unsupported Git metadata layout")
    require(not (gitdir / "index").is_symlink() and not (gitdir / "config").is_symlink(),
            "Git metadata links refused")
    # Reject local mechanisms that could execute filters or hooks or redirect
    # the checkout/index; system and global configurations are ignored above.
    keys = git(repo, "config", "--local", "--no-includes", "--name-only", "--list", "-z")
    denied = ("include.", "includeif.", "filter.", "diff.", "alias.", "extensions.",
              "core.fsmonitor", "core.hookspath", "core.attributesfile",
              "core.worktree", "core.sparsecheckout", "core.ignorestat", "core.checkstat", "core.trustctime")
    for key in keys.decode("utf8").lower().split("\0"):
        require(not any(key.startswith(d) for d in denied), "unsupported local Git configuration key")
    require(Path(git(repo, "rev-parse", "--show-toplevel").decode("utf8").strip()).resolve() == repo,
            "checkout root required")
    head = git(repo, "rev-parse", "--verify", "HEAD").decode().strip()
    tree = git(repo, "rev-parse", "--verify", "HEAD^{tree}").decode().strip()
    require((head, tree) == (plan.commit, plan.tree), "HEAD/tree differs from exact upstream pin")
    # Git status can ignore explicitly marked index entries even if modified.
    # Check all index tags; a complete ordinary checkout contains no skipped
    # or assume-unchanged entries. No sparse checkout or hidden local overlay.
    tags = git(repo, "ls-files", "-v", "-z")
    require(all(x.startswith(b"H ") for x in tags.split(b"\0") if x),
            "skip-worktree/assume-unchanged or nonordinary index entry")
    require(git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                "--ignored=matching") == b"", "checkout must be completely clean, including ignored files")
    version = safe_path(repo, "browser/config/version.txt").read_bytes().decode("ascii").strip()
    require(version == plan.version, "version mismatch")
    for f in plan.files:
        location = safe_path(repo, f.path, new=f.base is None)
        if f.base is None:
            require(not location.exists(), "new path already exists")
            require(git(repo, "ls-files", "--", f.path) == b"", "new path already tracked")
        else:
            data = location.read_bytes()
            require(blob(data) == f.base, "base worktree blob mismatch: " + f.path)
            entry = git(repo, "ls-files", "--stage", "-z", "--", f.path)
            expected = f"100644 {f.base} 0\t{f.path}\0".encode()
            require(entry == expected, "index mismatch: " + f.path)
            require(git(repo, "cat-file", "blob", f"HEAD:{f.path}") == data,
                    "base HEAD blob mismatch: " + f.path)


def patch_paths(repo, patches):
    raw = git(repo, "apply", "--numstat", "-z", *patches)
    result = []
    for record in raw.split(b"\0"):
        if not record:
            continue
        pieces = record.split(b"\t", 2)
        require(len(pieces) == 3 and pieces[0].isdigit() and pieces[1].isdigit()
                and pieces[2], "binary/rename/invalid patch path")
        result.append(pieces[2].decode("utf8"))
    require(len(result) == len(set(result)), "duplicate patch path")
    return set(result)


def verify_applied(repo, plan):
    expected = {f.path for f in plan.files}
    changed = git(repo, "diff", "--cached", "--name-only", "--no-renames", "-z", "--")
    require({p.decode("utf8") for p in changed.split(b"\0") if p} == expected,
            "staged paths differ from reviewed overlay")
    require(not git(repo, "diff", "--name-only", "-z", "--"), "unexpected unstaged changes")
    require(not git(repo, "ls-files", "--others", "--exclude-standard", "-z"), "unexpected new untracked path")
    require(not git(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "-z"), "unexpected new ignored path")
    for f in plan.files:
        data = safe_path(repo, f.path).read_bytes()
        require(blob(data) == f.patched and digest(data) == f.sha256,
                "post-apply hash mismatch: " + f.path)
        expected_entry = f"100644 {f.patched} 0\t{f.path}\0".encode()
        require(git(repo, "ls-files", "--stage", "-z", "--", f.path) == expected_entry,
                "post-apply index mismatch: " + f.path)


def prepare(repo, plan, *, apply=False):
    repo = Path(repo).resolve(strict=True)
    check_checkout(repo, plan)
    require(patch_paths(repo, plan.patches) == {f.path for f in plan.files},
            "patch paths differ from manifest")
    git(repo, "apply", "--check", "--index", "--whitespace=error-all", *plan.patches)
    if apply:
        # No partial/three-way or force fallback. Don't reset someone else's
        # work if a concurrent change invalidates the post-apply check.
        git(repo, "apply", "--index", "--whitespace=error-all", *plan.patches)
        verify_applied(repo, plan)
    return {"result": "applied-and-verified" if apply else "preflight-ok",
            "upstreamCommit": plan.commit, "upstreamTree": plan.tree,
            "patches": len(plan.patches), "changedPaths": len(plan.files),
            "nativeBuild": False, "nativeRuntime": False, "releaseReady": False}


EXPECTED_CONFIG = {
    "MOZ_BUILD_APP": "browser",
    "MOZ_APP_VENDOR": "Yume",
    "MOZ_APP_PROFILE": "YumeBrowserDev",
    "MOZ_APP_BASENAME": "YumeDev",
    "MOZ_APP_NAME": "yumedev",
    "MOZ_APP_DISPLAYNAME": "Yume Dev",
    "MOZ_APP_REMOTINGNAME": "yumedev-source",
    "MOZ_APP_ID": "{ec8030f7-c20a-464f-9b0e-13a3a9e97384}",
    "MOZ_UPDATE_CHANNEL": "yume-source-dev",
    "MOZ_BRANDING_DIRECTORY": "browser/branding/unofficial",
}
MUST_ENABLE = ("MOZ_REQUIRE_SIGNING", "MOZ_SANDBOX", "MOZ_VERIFY_MAR_SIGNATURE")
MUST_NOT_ENABLE = (
    "MOZ_UPDATER", "MOZ_MAINTENANCE_SERVICE", "MOZ_UPDATE_AGENT",
    "MOZ_OFFICIAL_BRANDING", "MOZILLA_OFFICIAL", "BUILT_BY_MOZILLA",
    "DISABLE_UPDATER_AUTHENTICODE_CHECK", "MOZ_UNSIGNED_APP_SCOPE",
    "MOZ_UNSIGNED_SYSTEM_SCOPE", "MOZ_ALLOW_ADDON_SIDELOAD",
)


def enabled(value):
    return value is True or type(value) is int and value == 1 or value == "1"


def disabled(value):
    return value is None or value is False or type(value) is int and value == 0 or value in ("", "0")


def verify_config(data):
    """Validate data exported by mach environment --format=json --verbose.
    Not a signature, attestation, runtime proof or permission to distribute.
    """
    obj = json_bytes(data, limit=16 * 1024 * 1024)
    substs, defines = obj.get("substs"), obj.get("defines")
    require(isinstance(substs, dict) and isinstance(defines, dict), "missing verbose configure evidence")
    for name, value in EXPECTED_CONFIG.items():
        require(substs.get(name) == value, "configure identity mismatch: " + name)
    for name in MUST_ENABLE:
        require(enabled(substs.get(name)) and enabled(defines.get(name)),
                "required build security flag missing/disabled: " + name)
    for name in MUST_NOT_ENABLE:
        require(disabled(substs.get(name)) and disabled(defines.get(name)),
                "forbidden development flag: " + name)
    return {"result": "configure-values-match-dev-contract", "nativeRuntime": False, "releaseReady": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "apply"):
        sub = commands.add_parser(name, help="validate exact pinned disposable checkout" if name == "check"
                                  else "explicitly stage both reviewed source patches")
        sub.add_argument("--checkout", required=True, type=Path)
        if name == "apply":
            sub.add_argument("--confirm-source-dev-only", action="store_true", required=True)
    verify = commands.add_parser("verify-config", help="check local data-only verbose config JSON")
    verify.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan = load_plan()
        if args.command == "verify-config":
            require(args.evidence.stat().st_size <= 16 * 1024 * 1024, "configuration evidence too large")
            report = verify_config(args.evidence.read_bytes())
        else:
            # The operator, not this script, chooses/creates the disposable
            # checkout. Reject any nested/symlink root and never touch a profile.
            require(not args.checkout.is_symlink(), "checkout root link not allowed")
            report = prepare(args.checkout, plan, apply=args.command == "apply")
        print(json.dumps(report, indent=2))
        return 0
    except (Refused, OSError, UnicodeError) as exc:
        print("Yume source preflight refused:", exc if isinstance(exc, Refused) else type(exc).__name__,
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
