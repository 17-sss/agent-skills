#!/usr/bin/env python3
"""Fingerprint one local review target or a single pre-screened packet. No files written."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


def git(root: Path, *args: str, allow_missing: bool = False) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(
        ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
         "-c", "core.warnAmbiguousRefs=true", *args],
        cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    # ls-files may exit successfully after omitting an unreadable directory.
    # Diagnostics can also contain sensitive paths. Never forward them.
    if result.stderr:
        raise ValueError
    if result.returncode == 1 and allow_missing:
        return b""
    if result.returncode:
        raise ValueError
    return result.stdout


def resolve(root: Path, ref: str, *, allow_unborn: bool = False) -> bytes:
    flags = ("--quiet",) if allow_unborn else ()
    commit = git(root, "rev-parse", "--verify", *flags, "--end-of-options",
                 ref + "^{commit}", allow_missing=allow_unborn).strip()
    if not commit:
        branch = git(root, "symbolic-ref", "--quiet", "HEAD").rstrip(b"\n")
        if git(root, "for-each-ref", "--format=%(refname)", os.fsdecode(branch)):
            raise ValueError
        return b"unborn:" + branch
    return commit


def frame(digest, value: bytes) -> None:
    digest.update(len(value).to_bytes(8, "big"))
    digest.update(value)


def file_digest(path: Path, info: os.stat_result) -> bytes:
    digest = hashlib.sha256()
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                           | getattr(os, "O_NONBLOCK", 0)), "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or not os.path.samestat(before, info):
            raise ValueError
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        after = os.fstat(stream.fileno())
        if (before.st_size, before.st_ctime_ns) != (after.st_size, after.st_ctime_ns):
            raise ValueError
    return digest.digest()


def include_entry(digest, root: Path, relative: Path, *, tracked: bool = False) -> None:
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise ValueError
    frame(digest, os.fsencode(relative))
    path = root / relative
    if path.parent.resolve() != path.parent:
        raise ValueError
    try:
        info = path.lstat()
    except FileNotFoundError:
        if not tracked:
            raise
        frame(digest, b"deleted")
        return
    if stat.S_ISLNK(info.st_mode):
        frame(digest, b"symlink")
        frame(digest, os.fsencode(os.readlink(path)))
    elif stat.S_ISREG(info.st_mode):
        frame(digest, b"file")
        frame(digest, (info.st_mode & 0o111).to_bytes(2, "big"))
        frame(digest, file_digest(path, info))
    else:
        raise ValueError


def current(digest, root: Path) -> None:
    # Git runs in the selected root with repository overrides removed. Do not
    # silently fingerprint a different index from the one the caller reviewed.
    if "GIT_INDEX_FILE" in os.environ:
        index_path = git(root, "rev-parse", "--git-path", "index").rstrip(b"\n")
        if Path(os.environ["GIT_INDEX_FILE"]).resolve() != (root / os.fsdecode(index_path)).resolve():
            raise ValueError
    frame(digest, resolve(root, "HEAD", allow_unborn=True))
    # Index object IDs bind staged bytes. Read working bytes directly to avoid clean filters,
    # textconv, external diff drivers and false negatives from cached stat information.
    index = git(root, "ls-files", "--stage", "-z")
    frame(digest, index)
    # Intent-to-add and a staged empty file can have identical ls-files records.
    # Compare the actual staged paths without running filters on the worktree.
    frame(digest, git(root, "diff", "--cached", "--name-only", "-z", "--no-renames",
                      "--no-ext-diff", "--no-textconv", "--ita-invisible-in-index", "--"))
    for record in index.split(b"\0"):
        if not record:
            continue
        fields, name = record.split(b"\t", 1)
        mode, _, stage = fields.split()
        if mode == b"160000" or stage != b"0":
            raise ValueError
        include_entry(digest, root, Path(os.fsdecode(name)), tracked=True)
    frame(digest, b"untracked")
    for name in sorted(git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0")):
        if name:
            include_entry(digest, root, Path(os.fsdecode(name)))


def fingerprint(args: argparse.Namespace) -> str:
    if args.scope == "packet":
        path = Path(args.path)
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError
        return file_digest(path, info).hex()

    root = Path(args.root).resolve(strict=True)
    digest = hashlib.sha256()
    frame(digest, b"review-gate-v1")
    frame(digest, args.scope.encode())
    frame(digest, os.fsencode(root))
    if args.scope == "files":
        for path in sorted(set(map(Path, args.paths)), key=os.fsencode):
            include_entry(digest, root, path)
    elif git(root, "rev-parse", "--show-toplevel").rstrip(b"\n") != os.fsencode(root):
        raise ValueError
    elif args.scope == "current":
        current(digest, root)
    elif args.scope == "commit":
        # A commit's object ID binds its tree and ordered parent IDs, including root commits.
        frame(digest, resolve(root, args.ref))
    else:
        base, head = resolve(root, args.base), resolve(root, args.head)
        bases = git(root, "merge-base", "--all", base.decode(), head.decode()).splitlines()
        if len(bases) != 1:
            raise ValueError
        for oid in (base, head, bases[0]):
            frame(digest, oid)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Resolved project root for original targets")
    parser.add_argument("--expect", help="Compare with a previous digest without printing the new one")
    commands = parser.add_subparsers(dest="scope", required=True)
    commands.add_parser("current")
    commands.add_parser("commit").add_argument("ref")
    branch = commands.add_parser("range")
    branch.add_argument("base")
    branch.add_argument("head", nargs="?", default="HEAD")
    commands.add_parser("files").add_argument("paths", nargs="+")
    commands.add_parser("packet").add_argument("path", help="One already sanitized packet")
    args = parser.parse_args()
    try:
        if args.expect is not None and not re.fullmatch("[0-9a-f]{64}", args.expect):
            raise ValueError
        result = fingerprint(args)
    except (OSError, ValueError, RuntimeError):
        print("INCONCLUSIVE: cannot verify the complete target or packet", file=sys.stderr)
        return 2
    if args.expect is None:
        print(result)
    elif args.expect != result:
        print("INCONCLUSIVE: fingerprint changed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
