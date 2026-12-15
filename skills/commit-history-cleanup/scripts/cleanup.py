#!/usr/bin/env python3
"""Inspect branch history or run a pinned, selective interactive rebase."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from uuid import uuid4


class Stop(Exception):
    """The requested rewrite cannot safely proceed."""


def require(condition, reason):
    if not condition:
        raise Stop(reason)


@dataclass(frozen=True)
class Commit:
    oid: str
    parents: list[str]
    tree: str
    author: str
    message: str
    signed: bool

    @property
    def identity(self):
        return self.author.rsplit(" ", 2)[0]

    @property
    def subject(self):
        return self.message.partition("\n")[0]


@dataclass(frozen=True)
class Step:
    action: str
    members: list[Commit]
    message: str
    expected_tree: str | None

    def preview(self):
        return dict(action=self.action, commits=[c.oid for c in self.members],
                    subject=self.message.partition("\n")[0])


class Repository:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
                        GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", LC_ALL="C")
        for key in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                    "GIT_OBJECT_DIRECTORY", "GIT_NAMESPACE"):
            require(key not in self.env, f"Unset {key} before selecting a repository.")
        require(self.git("rev-parse", "--is-inside-work-tree") == "true", "Expected a working tree.")
        self.path = Path(self.git("rev-parse", "--show-toplevel"))
        self.gitdir = Path(self.git("rev-parse", "--absolute-git-dir"))

    def git(self, *args, env=None, strict=False):
        result = subprocess.run(
            ["git", "--no-pager", *args], cwd=self.path, env=env or self.env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if result.returncode or (strict and result.stderr):
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Stop(detail or f"git {args[0]} failed ({result.returncode})")
        return result.stdout.decode("utf-8").rstrip("\n")

    def resolve(self, ref):
        # Git may warn and still resolve an ambiguous branch/tag name successfully.
        return self.git("-c", "core.warnAmbiguousRefs=true", "rev-parse", "--verify",
                        "--end-of-options", ref + "^{commit}", strict=True)

    def branch(self):
        return self.git("rev-parse", "--symbolic-full-name", "HEAD")

    def changes(self):
        raw = self.git("status", "--porcelain=v1", "-z", "--no-renames",
                       "--untracked-files=normal", "--ignore-submodules=none")
        return [entry[:2] for entry in raw.split("\0") if entry]

    def other_refs(self, first, branch):
        refs = self.git("for-each-ref", "--contains=" + first, "--format=%(refname)",
                        "refs/heads", "refs/remotes", "refs/tags")
        return [ref for ref in refs.splitlines() if ref != branch]

    def hidden_overlap(self, parent, head):
        # Replaying an old tracked path can silently overwrite a now-ignored file.
        # Include ignored directories without walking dependency and build trees.
        others = self.git("ls-files", "--others", "--directory", "--no-empty-directory", "-z")
        hidden = {p.rstrip("/").casefold() for p in others.split("\0") if p}
        tracked = self.git("ls-files", "-v", "-z")
        hidden.update(p[2:].casefold() for p in tracked.split("\0")
                      if p and (p[0] == "S" or p[0].islower()))
        if not hidden:
            return False
        paths = self.git("log", "--format=", "--no-show-signature", "--no-renames",
                         "--name-only", "-z", f"{parent}..{head}", "--")
        touched = {p.casefold() for p in paths.split("\0") if p}
        for names, candidates in ((touched, hidden), (hidden, touched)):
            for name in names:
                while name:
                    if name in candidates:
                        return True
                    name = name.rpartition("/")[0]
        return False

    def series(self, fork, head):
        ids = self.git("rev-list", "--reverse", "--topo-order", f"{fork}..{head}", "--")
        commits = []
        for oid in ids.splitlines():
            header, _, message = self.git("cat-file", "commit", oid).partition("\n\n")
            commits.append(Commit(
                oid, re.findall(r"^parent (\w+)$", header, re.M),
                header.partition("\n")[0].removeprefix("tree "),
                re.search(r"^author (.*)$", header, re.M)[1], message,
                bool(re.search(r"^gpgsig(?:-sha256)? ", header, re.M)),
            ))
        return commits

    def blockers(self, branch):
        reasons = []
        if not branch.startswith("refs/heads/"):
            reasons.append("Detached HEAD")
        defaults = {"main", "master", "develop", "trunk"}
        for ref in self.git("for-each-ref", "--format=%(symref)", "refs/remotes").splitlines():
            if ref.startswith("refs/remotes/"):
                defaults.add(ref.split("/", 3)[-1])
        if branch.removeprefix("refs/heads/") in defaults:
            reasons.append("Integration or default branch")
        if self.changes():
            reasons.append("Dirty worktree or index")
        for marker in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_START",
                       "rebase-merge", "rebase-apply", "sequencer", "index.lock"):
            if (self.gitdir / marker).exists():
                reasons.append(f"Operation in progress ({marker})")
        if self.git("rev-parse", "--is-shallow-repository") == "true":
            reasons.append("Shallow history")
        if self.git("replace", "-l"):
            reasons.append("Replacement objects")
        return reasons


def inspect(repo, base):
    head = repo.resolve("HEAD")
    branch = repo.branch()
    base_oid = repo.resolve(base)
    # Normalize relative revisions before the verification break detaches HEAD.
    base = repo.git("rev-parse", "--symbolic-full-name", "--verify", "--end-of-options",
                    base, strict=True) or base_oid
    bases = repo.git("merge-base", "--all", base_oid, head).splitlines()
    require(len(bases) == 1, "Expected one unambiguous merge base.")
    fork = bases[0]
    commits = repo.series(fork, head)
    blockers = repo.blockers(branch)
    if any(len(c.parents) != 1 for c in commits):
        blockers.append("Non-linear history")
    authors = {}
    inventory = []
    for c in commits:
        inventory.append(dict(oid=c.oid, subject=c.subject, signed=c.signed,
                              author=authors.setdefault(c.identity, len(authors) + 1)))
    plan = dict(worktree=str(repo.path), branch=branch, base=base, base_oid=base_oid,
                head=head, groups=[])
    return commits, dict(plan=plan, fork=fork, tree=repo.git("rev-parse", head + "^{tree}"),
                         commits=inventory, blockers=blockers)


def group_series(commits, groups):
    """Unlisted commits stay in order. A group always replaces its earliest member."""
    positions = {c.oid: i for i, c in enumerate(commits)}
    used = set()
    by_first = {}
    for group in groups:
        require(isinstance(group, dict), "Expected a group object.")
        action = group.get("action")
        require(action in ("fixup", "squash"), "Only fixup and squash are supported.")
        fields = {"action", "commits"} | ({"message"} if action == "squash" else set())
        require(set(group) == fields, f"Expected fields {sorted(fields)}.")
        ids = group["commits"]
        require(isinstance(ids, list) and len(ids) >= 2, "A group needs at least two commits.")
        members = []
        for oid in ids:
            require(isinstance(oid, str) and oid in positions, "Expected an in-range full commit ID.")
            require(oid not in used, "Each commit can belong to only one group.")
            require(not members or positions[oid] > positions[members[-1].oid],
                    "Group members must be oldest first.")
            used.add(oid)
            members.append(commits[positions[oid]])
        require(len({c.identity for c in members}) == 1, "Cannot fold across different authors.")
        message = group.get("message", members[0].message)
        require(isinstance(message, str) and message.strip() and "\x00" not in message,
                "A squash needs a complete commit message.")
        for c in members:
            for line in c.message.splitlines():
                if re.match(r"(?i)^(signed-off-by|co-authored-by|change-id|reviewed-by):", line):
                    require(line in message.splitlines(), "The fold would lose an attribution or review trailer.")
        by_first[ids[0]] = (action, members, message.rstrip("\n"))
    # Whenever exactly the first N original commits have been replayed, the
    # intermediate tree must also match. A nonadjacent fold delays that check.
    steps = []
    covered = furthest = 0
    for c in commits:
        if c.oid in used and c.oid not in by_first:
            continue
        action, members, message = by_first.get(c.oid, ("pick", [c], c.message))
        covered += len(members)
        furthest = max(furthest, positions[members[-1].oid] + 1)
        tree = commits[covered - 1].tree if covered == furthest else None
        steps.append(Step(action, members, message, tree))
    return steps


def verify(repo, fork, tree, series):
    head = repo.resolve("HEAD")
    require(repo.git("rev-parse", head + "^{tree}") == tree, "Final tree differs from the original.")
    rewritten = repo.series(fork, head)
    require(len(series) == len(rewritten), "Unexpected rewritten commit count.")
    parent = fork
    mapping = {}
    for step, commit in zip(series, rewritten):
        require(commit.parents == [parent], "Rewritten parents differ from the plan.")
        require(commit.author == step.members[0].author and commit.message == step.message,
                f"Unexpected author or message at {commit.oid}.")
        require(step.expected_tree is None or commit.tree == step.expected_tree,
                f"Intermediate tree differs at {commit.oid}.")
        for old in step.members:
            mapping[old.oid] = commit.oid
        parent = commit.oid
    require(not repo.changes(), "Worktree or index changed during the rebase.")
    return head, mapping


def prepare_editors(repo, folder, suffix, original):
    editor = shutil.copyfile(Path(__file__).with_name("rebase_editor.py"), folder / "editor.py")
    command = shlex.join([sys.executable, "-I", str(editor)])
    lines = []
    for i, step in enumerate(suffix):
        lines.append(f"pick {step.members[0].oid}")
        lines.extend(f"{step.action} {c.oid}" for c in step.members[1:])
        if step.action == "squash":
            (folder / f"message-{i:09}").write_text(step.message + "\n", encoding="utf-8")
    # Git holds the original branch at its old tip until we continue past this break.
    (folder / "sequence").write_text("\n".join(lines + ["break", ""]), encoding="ascii")
    (folder / "original").write_text("\n".join(c.oid for c in original), encoding="ascii")
    return dict(repo.env, GIT_SEQUENCE_EDITOR=command + " sequence", GIT_EDITOR=command + " message")


def rewrite(repo, report, series, start, original):
    plan = report["plan"]
    branch, head = plan["branch"], plan["head"]
    # Start at the first affected parent, preserving even the IDs of earlier commits.
    parent = original[start].parents[0]
    backup = f"refs/backup/commit-history-cleanup/{head[:12]}-{uuid4().hex[:12]}"
    with tempfile.TemporaryDirectory(prefix="history-cleanup-") as tmp:
        folder = Path(tmp)
        env = prepare_editors(repo, folder, series[start:], original[start:])
        require(repo.branch() == branch and repo.resolve("HEAD") == head
                and repo.resolve(plan["base"]) == plan["base_oid"], "Plan is stale.")
        require(not repo.blockers(branch) and not repo.hidden_overlap(parent, head),
                "Repository state changed before applying.")
        repo.git("update-ref", "--no-deref", backup, head, "")
        print(f"Original tip saved at {backup}", file=sys.stderr, flush=True)
        options = ("-c", "commit.cleanup=verbatim", "-c", "rebase.updateRefs=false",
                   "-c", "rebase.abbreviateCommands=false",
                   "-c", "rebase.instructionFormat=%s", "-c", "rerere.enabled=false",
                   "-c", "rebase.missingCommitsCheck=error", "rebase")
        state = repo.gitdir / "rebase-merge"
        try:
            repo.git(*options, "-i", "--no-autosquash", "--no-autostash", "--no-rebase-merges",
                     "--no-fork-point", "--empty=keep", parent, env=env)
            require(state.is_dir() and not (state / "git-rebase-todo").read_bytes().strip()
                    and repo.resolve(branch) == repo.resolve(backup) == head,
                    "Expected a verification break with the original branch and backup intact.")
            require(not list(folder.glob("message-*")), "Unconsumed squash messages.")
            candidate, mapping = verify(repo, report["fork"], report["tree"], series)
            require(repo.resolve(plan["base"]) == plan["base_oid"], "Base moved during the rebase.")
            repo.git(*options, "--continue", env=env)
        except (Stop, OSError, ValueError, KeyboardInterrupt):
            if (not (folder / "sequence").exists() and state.is_dir()
                    and (state / "orig-head").read_text().strip() == head
                    and (state / "head-name").read_text().strip() == branch
                    and repo.resolve(branch) == head):
                # Aborting would discard work added during replay. Only a clean
                # stop or an index containing solely unmerged paths is safe.
                conflicts = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}
                if set(repo.changes()) <= conflicts:
                    repo.git(*options, "--abort", env=env)
                    print("Rebase aborted. Check the original tip and status.", file=sys.stderr)
                else:
                    print("Rebase paused. Preserve additional changes before aborting.", file=sys.stderr)
            raise
    require(repo.branch() == branch and repo.resolve("HEAD") == candidate
            and repo.resolve(backup) == head and not repo.changes(), "Check branch and backup after rebase.")
    return dict(status="applied", branch=branch, before=head, after=candidate, backup=backup,
                tree=report["tree"], old_to_new=mapping, count=len(series))


def run(args):
    repo = Repository(args.repo)
    if not args.plan:
        require(not args.apply, "--apply requires a reviewed --plan.")
        commits, report = inspect(repo, args.base)
        report["other_refs"] = repo.other_refs(commits[0].oid, report["plan"]["branch"]) if commits else []
        return report
    raw = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
    plan = json.loads(raw)
    require(isinstance(plan, dict) and isinstance(plan.get("base"), str)
            and isinstance(plan.get("groups"), list), "Expected a plan with base and groups.")
    commits, report = inspect(repo, plan["base"])
    require(plan == dict(report["plan"], groups=plan["groups"]), "Stale or invalid plan. Inspect again.")
    if not plan["groups"]:
        return dict(status="unchanged", head=plan["head"], count=len(commits))
    series = group_series(commits, plan["groups"])
    start = next(i for i, step in enumerate(series) if step.action != "pick")
    if any(c.signed for c in commits[start:]):
        report["blockers"].append("Rewriting would invalidate a signature")
    if not report["blockers"] and repo.hidden_overlap(commits[start].parents[0], plan["head"]):
        report["blockers"].append("Replay overlaps ignored or hidden worktree paths")
    if not args.apply:
        return dict(status="preview", plan=plan, blockers=report["blockers"],
                    other_refs=repo.other_refs(commits[start].oid, plan["branch"]),
                    sequence=[step.preview() for step in series])
    require(not report["blockers"], ", ".join(report["blockers"]))
    return rewrite(repo, report, series, start, commits)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", required=True, help="Target working tree")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--base", help="Inspect commits since the fork with this local ref")
    source.add_argument("--plan", help="Preview a JSON plan from a file or - for stdin")
    parser.add_argument("--apply", action="store_true", help="Apply an authorized local plan")
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False, indent=2))
    except (Stop, OSError, ValueError) as error:
        sys.exit(f"Stopped: {error}")


if __name__ == "__main__":
    main()
